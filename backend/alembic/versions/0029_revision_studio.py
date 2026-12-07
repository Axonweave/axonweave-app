"""revision studio topics and notes

Topics and one-line notes derived from a subject's knowledge graph, a `recall_note` learner
evidence source, and a `revision_notes` AI usage kind.

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-07

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0029"
down_revision: str | None = "0028"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LAYOUTS = "'contrast', 'cycle', 'tree', 'flow', 'web', 'cluster'"
OLD_KINDS = (
    "'chat', 'embedding', 'generation', 'evaluation', 'extraction', "
    "'misconception', 'paper_analysis', 'research_writing'"
)
NEW_KINDS = f"{OLD_KINDS}, 'revision_notes'"


def upgrade() -> None:
    op.create_table(
        "revision_topics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "subject_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("subjects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("key", sa.String(64), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column(
            "chapter_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chapters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("layout_type", sa.String(12), nullable=False, server_default="cluster"),
        sa.Column("layout_reason", sa.String(200), nullable=False, server_default=""),
        sa.Column("layout_override", sa.String(12), nullable=True),
        sa.Column("parent_topic_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("graph_signature", sa.String(64), nullable=False, server_default=""),
        sa.Column("status", sa.String(8), nullable=False, server_default="stale"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("id", "user_id", name="uq_revision_topics_id_user"),
        sa.UniqueConstraint("user_id", "subject_id", "key", name="uq_revision_topics_key"),
        sa.ForeignKeyConstraint(
            ["parent_topic_id", "user_id"],
            ["revision_topics.id", "revision_topics.user_id"],
            ondelete="CASCADE",
            name="fk_revision_topics_parent_owner",
        ),
        sa.CheckConstraint(f"layout_type IN ({LAYOUTS})", name="ck_revision_topics_layout"),
        sa.CheckConstraint(
            f"layout_override IS NULL OR layout_override IN ({LAYOUTS})",
            name="ck_revision_topics_override",
        ),
        sa.CheckConstraint("status IN ('fresh', 'stale')", name="ck_revision_topics_status"),
    )
    op.create_index("ix_revision_topics_user_subject", "revision_topics", ["user_id", "subject_id"])
    op.create_index("ix_revision_topics_parent", "revision_topics", ["parent_topic_id"])

    op.create_table(
        "revision_notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("topic_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("concept_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(40), nullable=False),
        sa.Column("body", sa.String(90), nullable=False),
        sa.Column("body_source", sa.String(12), nullable=False, server_default="generated"),
        sa.Column("generation_hash", sa.String(64), nullable=False, server_default=""),
        sa.Column("source_chunk_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_quote", sa.String(300), nullable=False, server_default=""),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("id", "user_id", name="uq_revision_notes_id_user"),
        sa.UniqueConstraint("topic_id", "concept_id", name="uq_revision_notes_topic_concept"),
        sa.ForeignKeyConstraint(
            ["topic_id", "user_id"],
            ["revision_topics.id", "revision_topics.user_id"],
            ondelete="CASCADE",
            name="fk_revision_notes_topic_owner",
        ),
        sa.ForeignKeyConstraint(
            ["concept_id", "user_id"],
            ["knowledge_nodes.id", "knowledge_nodes.user_id"],
            ondelete="CASCADE",
            name="fk_revision_notes_concept_owner",
        ),
        sa.CheckConstraint(
            "body_source IN ('generated', 'user_edited')", name="ck_revision_notes_body_source"
        ),
        sa.CheckConstraint(
            "char_length(title) <= 40 AND char_length(body) <= 90",
            name="ck_revision_notes_lengths",
        ),
    )
    op.create_index("ix_revision_notes_user_topic", "revision_notes", ["user_id", "topic_id"])
    op.create_index("ix_revision_notes_concept", "revision_notes", ["concept_id"])

    op.drop_constraint("ck_learner_evidence_source", "learner_evidence", type_="check")
    op.create_check_constraint(
        "ck_learner_evidence_source",
        "learner_evidence",
        "source_type IN ('quiz_answer', 'flashcard_review', 'recall_note')",
    )
    op.drop_constraint("ck_ai_usage_request_kind", "ai_usage_records", type_="check")
    op.create_check_constraint(
        "ck_ai_usage_request_kind", "ai_usage_records", f"request_kind IN ({NEW_KINDS})"
    )


def downgrade() -> None:
    op.execute("DELETE FROM ai_usage_records WHERE request_kind = 'revision_notes'")
    op.drop_constraint("ck_ai_usage_request_kind", "ai_usage_records", type_="check")
    op.create_check_constraint(
        "ck_ai_usage_request_kind", "ai_usage_records", f"request_kind IN ({OLD_KINDS})"
    )
    op.execute("DELETE FROM learner_evidence WHERE source_type = 'recall_note'")
    op.drop_constraint("ck_learner_evidence_source", "learner_evidence", type_="check")
    op.create_check_constraint(
        "ck_learner_evidence_source",
        "learner_evidence",
        "source_type IN ('quiz_answer', 'flashcard_review')",
    )
    op.drop_index("ix_revision_notes_concept", table_name="revision_notes")
    op.drop_index("ix_revision_notes_user_topic", table_name="revision_notes")
    op.drop_table("revision_notes")
    op.drop_index("ix_revision_topics_parent", table_name="revision_topics")
    op.drop_index("ix_revision_topics_user_subject", table_name="revision_topics")
    op.drop_table("revision_topics")
