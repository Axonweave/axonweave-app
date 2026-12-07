"""The provider call behind Revision Studio notes: one request per topic, at most one correction.

Same safeguards as every other AI feature: the daily token quota is checked first, each provider
attempt writes one usage row, and nothing here logs passages, prompts or model replies. A failure
never raises to the caller as text: it returns None and the notes fall back to stored definitions.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import replace
from typing import Any

import structlog
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.errors import (
    AiQuotaExceededError,
    LLMContentBlockedError,
    LLMError,
    LLMNotConfiguredError,
)
from app.ai.model_registry import ModelConfig
from app.ai.orchestration.runtime import AiRuntime
from app.ai.prompts import revision_studio as prompts
from app.ai.prompts.registry import active_prompt
from app.ai.types import (
    FinishReason,
    LLMMessage,
    LLMRequest,
    LLMResponse,
    Role,
    TimeoutPolicy,
    Usage,
)
from app.ai.usage.pricing import estimate_cost, find_price
from app.models.llm_provider import LLMModel
from app.repositories.ai_catalog_repository import AiCatalogRepository
from app.repositories.ai_usage_repository import AiUsageRepository
from app.revision_studio.notes import ConceptInput, NoteDraft, NotesOutput, build_turn, verify_notes
from app.study.generators.base import OutputInvalid
from app.study.prompting import correction_turn
from app.study.validation import describe_errors, parse_json_object

logger = structlog.get_logger(__name__)

MAX_OUTPUT_TOKENS = 1500


class NoteGenerator:
    def __init__(self, db: AsyncSession, runtime: AiRuntime) -> None:
        self._db = db
        self._rt = runtime
        self._s = runtime.settings

    @property
    def configured(self) -> bool:
        return bool(self._rt.registry.configured)

    @property
    def prompt_version(self) -> str:
        prompt = active_prompt(prompts.NOTES_KEY)
        return f"{prompt.prompt_key}:v{prompt.version}"

    async def generate(
        self, user_id: uuid.UUID, concepts: list[ConceptInput]
    ) -> dict[uuid.UUID, NoteDraft] | None:
        """Verified notes for the concepts, or None when no provider answered (not configured,
        quota used up, provider error). An empty dict means the model answered but nothing in its
        answer was supported by the passages."""
        if not self.configured or not concepts:
            return None
        if await AiUsageRepository(self._db).tokens_today(user_id) >= self._s.ai_daily_token_quota:
            return None
        turn, tags = build_turn(concepts)
        try:
            cfg, catalog = await self._select_model()
        except LLMNotConfiguredError:
            return None
        prompt = active_prompt(prompts.NOTES_KEY)
        request = self._request(cfg, prompt.content, [LLMMessage(Role.user, turn)])
        schema = NotesOutput.model_json_schema()

        def parse(raw: str) -> dict[uuid.UUID, NoteDraft]:
            try:
                return verify_notes(NotesOutput.model_validate(parse_json_object(raw)), tags)
            except ValidationError as exc:
                raise OutputInvalid(describe_errors(exc)) from None

        try:
            response = await self._call(user_id, cfg, catalog, request, schema)
            try:
                return parse(response.content)
            except OutputInvalid as bad:
                retry = replace(
                    request,
                    messages=[
                        *request.messages,
                        LLMMessage(Role.assistant, response.content[: MAX_OUTPUT_TOKENS * 4]),
                        LLMMessage(Role.user, correction_turn(str(bad))),
                    ],
                )
                response = await self._call(user_id, cfg, catalog, retry, schema)
                try:
                    return parse(response.content)
                except OutputInvalid:
                    logger.info("revision_notes_output_invalid")
                    return {}
        except (LLMError, TimeoutError, AiQuotaExceededError) as exc:
            logger.warning("revision_notes_provider_failed", error_type=type(exc).__name__)
            return None

    async def _select_model(self) -> tuple[ModelConfig, LLMModel]:
        cfg = self._rt.registry.resolve(self._s.revision_notes_model or None)
        row = await AiCatalogRepository(self._db).get_model(cfg.internal_id)
        if row is None:
            raise LLMNotConfiguredError()
        return cfg, row

    def _request(
        self, cfg: ModelConfig, system_prompt: str, messages: list[LLMMessage]
    ) -> LLMRequest:
        s = self._s
        return LLMRequest(
            model=cfg.provider_model_id,
            messages=messages,
            max_output_tokens=min(MAX_OUTPUT_TOKENS, cfg.max_output_tokens or 10**9),
            system_prompt=system_prompt,
            temperature=cfg.default_temperature,
            timeouts=TimeoutPolicy(
                connect=s.llm_connect_timeout_seconds,
                generation=s.llm_generation_timeout_seconds,
                stream_inactivity=s.llm_stream_inactivity_timeout_seconds,
                overall=s.llm_overall_timeout_seconds,
            ),
            thinking_budget=s.llm_thinking_budget if cfg.capabilities.thinking_budget else None,
            request_tag="revision_notes",
        )

    async def _call(
        self,
        user_id: uuid.UUID,
        cfg: ModelConfig,
        catalog: LLMModel,
        request: LLMRequest,
        schema: dict[str, Any],
    ) -> LLMResponse:
        provider = self._rt.provider()
        started = time.monotonic()
        try:
            async with asyncio.timeout(self._s.llm_overall_timeout_seconds + 5):
                if cfg.capabilities.structured_output:
                    response = await provider.generate_structured(request, schema)
                else:
                    response = await provider.generate(request)
        except (LLMError, TimeoutError) as exc:
            code = exc.code if isinstance(exc, LLMError) else "LLM_TIMEOUT"
            await self._usage(user_id, cfg, catalog, Usage(), "failed", code, started, None)
            await self._db.commit()
            raise
        if response.finish_reason is FinishReason.content_filter:
            await self._usage(
                user_id,
                cfg,
                catalog,
                response.usage,
                "failed",
                LLMContentBlockedError.code,
                started,
                response,
            )
            await self._db.commit()
            raise LLMContentBlockedError
        await self._usage(user_id, cfg, catalog, response.usage, "success", None, started, response)
        await self._db.commit()
        return response

    async def _usage(
        self,
        user_id: uuid.UUID,
        cfg: ModelConfig,
        catalog: LLMModel,
        usage: Usage,
        status: str,
        error_code: str | None,
        started: float,
        response: LLMResponse | None,
    ) -> None:
        """One `ai_usage_records` row per provider attempt; counts toward the daily quota."""
        price = find_price(cfg.provider, cfg.provider_model_id)
        cost = estimate_cost(price, usage)
        await AiUsageRepository(self._db).add(
            user_id=user_id,
            provider_id=catalog.provider_id,
            model_id=catalog.id,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            reasoning_tokens=usage.reasoning_tokens,
            usage_source=usage.source.value,
            estimated_cost=cost,
            currency=price.currency if cost is not None and price is not None else None,
            pricing_version=price.pricing_version
            if cost is not None and price is not None
            else None,
            request_kind="revision_notes",
            request_status=status,
            error_code=error_code,
            duration_ms=int((time.monotonic() - started) * 1000),
            provider_request_id=response.provider_request_id if response else None,
        )
