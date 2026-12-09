"""Persist provider Retry-After guidance without performing a retry."""

from alembic import op
import sqlalchemy as sa

revision = "20261209_05"
down_revision = "20261209_04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("provider_submissions", sa.Column("retry_after_seconds", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("provider_submissions", "retry_after_seconds")
