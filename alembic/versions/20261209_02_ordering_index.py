"""Optimize tenant invoice pagination ordering.

Revision ID: 20261209_02
Revises: 20261209_01
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261209_02"
down_revision: str | None = "20261209_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index("ix_invoices_tenant_created", table_name="invoices")
    op.execute(
        "CREATE INDEX ix_invoices_tenant_created "
        "ON invoices (tenant_id, created_at DESC, id ASC)"
    )


def downgrade() -> None:
    op.drop_index("ix_invoices_tenant_created", table_name="invoices")
    op.create_index("ix_invoices_tenant_created", "invoices", ["tenant_id", "created_at"])
