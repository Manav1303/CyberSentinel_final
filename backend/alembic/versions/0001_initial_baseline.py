"""Initial Phase 1 baseline migration.

Revision ID: 0001_initial_baseline
Revises:
Create Date: 2026-12-20
"""

from collections.abc import Sequence

revision: str = "0001_initial_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Phase 1 establishes Alembic migration tracking before Phase 2 domain tables.
    pass


def downgrade() -> None:
    pass
