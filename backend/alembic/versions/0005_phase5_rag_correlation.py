"""Phase 5 knowledge_documents, knowledge_chunks, vulnerability_relations, remediations.

Revision ID: 0005_phase5_rag_correlation
Revises: 0004_phase4_agent_runs
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005_phase5_rag_correlation"
down_revision: str | None = "0004_phase4_agent_runs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_name", sa.String(length=128), nullable=False),
        sa.Column("source_version", sa.String(length=64), nullable=False),
        sa.Column("source_url", sa.String(length=1024), nullable=True),
        sa.Column("license_info", sa.String(length=255), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_knowledge_documents_source_name"),
        "knowledge_documents",
        ["source_name"],
        unique=False,
    )

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("document_id", sa.String(length=36), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("cwe_ids", sa.JSON(), nullable=False),
        sa.Column("keywords", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id"], ["knowledge_documents.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_knowledge_chunks_document_id"),
        "knowledge_chunks",
        ["document_id"],
        unique=False,
    )

    op.create_table(
        "vulnerability_relations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_finding_id", sa.String(length=36), nullable=False),
        sa.Column("target_finding_id", sa.String(length=36), nullable=False),
        sa.Column("relation_type", sa.String(length=64), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["source_finding_id"], ["findings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_finding_id"], ["findings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_vulnerability_relations_source_finding_id"),
        "vulnerability_relations",
        ["source_finding_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_vulnerability_relations_target_finding_id"),
        "vulnerability_relations",
        ["target_finding_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_vulnerability_relations_relation_type"),
        "vulnerability_relations",
        ["relation_type"],
        unique=False,
    )

    op.create_table(
        "remediations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("finding_id", sa.String(length=36), nullable=False),
        sa.Column("framework", sa.String(length=64), nullable=False),
        sa.Column("recommendation", sa.Text(), nullable=False),
        sa.Column("proposed_patch", sa.Text(), nullable=True),
        sa.Column("references", sa.JSON(), nullable=False),
        sa.Column("review_state", sa.String(length=32), nullable=False),
        sa.Column("risk_score", sa.String(length=16), nullable=False),
        sa.Column("risk_factors", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["finding_id"], ["findings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_remediations_finding_id"), "remediations", ["finding_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_remediations_finding_id"), table_name="remediations")
    op.drop_table("remediations")
    op.drop_index(
        op.f("ix_vulnerability_relations_relation_type"),
        table_name="vulnerability_relations",
    )
    op.drop_index(
        op.f("ix_vulnerability_relations_target_finding_id"),
        table_name="vulnerability_relations",
    )
    op.drop_index(
        op.f("ix_vulnerability_relations_source_finding_id"),
        table_name="vulnerability_relations",
    )
    op.drop_table("vulnerability_relations")
    op.drop_index(op.f("ix_knowledge_chunks_document_id"), table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")
    op.drop_index(
        op.f("ix_knowledge_documents_source_name"), table_name="knowledge_documents"
    )
    op.drop_table("knowledge_documents")
