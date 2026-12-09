"""One small door to the existing AI provider layer for the intelligence modules.

Code does the selecting and ranking; the model only writes language. `write_json` sends one prompt
and returns the parsed JSON object, or None when no provider answered (not configured, quota used,
provider error, unusable output). Each provider attempt writes one usage row, the daily token quota
is checked first, and nothing here logs prompts or replies. Callers must verify anything the model
says against their own data before showing it."""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.errors import AiQuotaExceededError, LLMError, LLMNotConfiguredError
from app.ai.orchestration.runtime import AiRuntime
from app.ai.types import FinishReason, LLMMessage, LLMRequest, Role, TimeoutPolicy, Usage
from app.ai.usage.pricing import estimate_cost, find_price
from app.repositories.ai_catalog_repository import AiCatalogRepository
from app.repositories.ai_usage_repository import AiUsageRepository
from app.study.generators.base import OutputInvalid
from app.study.validation import parse_json_object

logger = structlog.get_logger(__name__)

MAX_OUTPUT_TOKENS = 800  # short labels and one example; nothing long


async def write_json(
    db: AsyncSession,
    runtime: AiRuntime,
    user_id: uuid.UUID,
    *,
    system_prompt: str,
    user_turn: str,
    schema: dict[str, Any],
    tag: str,
) -> dict[str, Any] | None:
    """Parsed JSON object from the model, or None on any failure."""
    s = runtime.settings
    if not runtime.registry.configured:
        return None
    if await AiUsageRepository(db).tokens_today(user_id) >= s.ai_daily_token_quota:
        return None
    try:
        cfg = runtime.registry.resolve(s.revision_notes_model or None)
    except LLMError:
        return None
    catalog = await AiCatalogRepository(db).get_model(cfg.internal_id)
    if catalog is None:
        return None
    request = LLMRequest(
        model=cfg.provider_model_id,
        messages=[LLMMessage(Role.user, user_turn)],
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
        request_tag=tag,
    )
    provider = runtime.provider()
    started = time.monotonic()
    usage = Usage()
    status, code, response = "failed", None, None
    try:
        async with asyncio.timeout(s.llm_overall_timeout_seconds + 5):
            if cfg.capabilities.structured_output:
                response = await provider.generate_structured(request, schema)
            else:
                response = await provider.generate(request)
        usage = response.usage
        if response.finish_reason is FinishReason.content_filter:
            code = "LLM_CONTENT_BLOCKED"
        else:
            status = "success"
    except (LLMError, TimeoutError, AiQuotaExceededError, LLMNotConfiguredError) as exc:
        code = exc.code if isinstance(exc, LLMError) else "LLM_TIMEOUT"
    price = find_price(cfg.provider, cfg.provider_model_id)
    cost = estimate_cost(price, usage)
    await AiUsageRepository(db).add(
        user_id=user_id,
        provider_id=catalog.provider_id,
        model_id=catalog.id,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        reasoning_tokens=usage.reasoning_tokens,
        usage_source=usage.source.value,
        estimated_cost=cost,
        currency=price.currency if cost is not None and price is not None else None,
        pricing_version=price.pricing_version if cost is not None and price is not None else None,
        request_kind="generation",
        request_status=status,
        error_code=code,
        duration_ms=int((time.monotonic() - started) * 1000),
        provider_request_id=response.provider_request_id if response else None,
    )
    await db.commit()
    if status != "success" or response is None:
        logger.info("intelligence_llm_failed", tag=tag, code=code)
        return None
    try:
        return parse_json_object(response.content)
    except OutputInvalid:
        logger.info("intelligence_llm_unparseable", tag=tag)
        return None
