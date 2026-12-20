"""Phase 4 agent_runs table.

Revision ID: 0004_phase4_agent_runs
Revises: 0003_phase3_scans_findings
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_phase4_agent_runs"
down_revision: str | None = "0003_phase3_scans_findings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workflow_name", sa.String(length=128), nullable=False),
        sa.Column("finding_id", sa.String(length=36), nullable=True),
        sa.Column("target_id", sa.String(length=36), nullable=True),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("model", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("observed_evidence", sa.JSON(), nullable=False),
        sa.Column("analysis_output", sa.JSON(), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False),
        sa.Column("completion_tokens", sa.Integer(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["finding_id"], ["findings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_id"], ["targets.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_agent_runs_workflow_name"), "agent_runs", ["workflow_name"], unique=False
    )
    op.create_index(
        op.f("ix_agent_runs_finding_id"), "agent_runs", ["finding_id"], unique=False
    )
    op.create_index(
        op.f("ix_agent_runs_target_id"), "agent_runs", ["target_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_agent_runs_target_id"), table_name="agent_runs")
    op.drop_index(op.f("ix_agent_runs_finding_id"), table_name="agent_runs")
    op.drop_index(op.f("ix_agent_runs_workflow_name"), table_name="agent_runs")
    op.drop_table("agent_runs")
