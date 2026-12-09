"""Create tenants, invoices and invoice items.

Revision ID: 20261209_01
Revises:
Create Date: 2026-12-09
"""

from collections.abc import Sequence
from uuid import UUID

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261209_01"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), server_default=sa.text("'active'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('active', 'suspended')", name="ck_tenants_status"),
        sa.UniqueConstraint("name", name="uq_tenants_name"),
    )
    op.create_table(
        "invoices",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reference_number", sa.String(80), nullable=False),
        sa.Column("seller_name", sa.String(120), nullable=False),
        sa.Column("seller_tax_id", sa.String(40)),
        sa.Column("seller_email", sa.String(254)),
        sa.Column("buyer_name", sa.String(120), nullable=False),
        sa.Column("buyer_tax_id", sa.String(40)),
        sa.Column("buyer_email", sa.String(254)),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=False),
        sa.Column("subtotal", sa.Numeric(14, 2), nullable=False),
        sa.Column("tax_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("total_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("status", sa.String(20), server_default=sa.text("'received'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("subtotal >= 0", name="ck_invoices_subtotal_nonnegative"),
        sa.CheckConstraint("tax_amount >= 0", name="ck_invoices_tax_nonnegative"),
        sa.CheckConstraint("total_amount >= 0", name="ck_invoices_total_nonnegative"),
        sa.CheckConstraint("status IN ('received')", name="ck_invoices_status"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], name="fk_invoices_tenant_id_tenants", ondelete="RESTRICT"),
        sa.UniqueConstraint("tenant_id", "reference_number", name="uq_invoices_tenant_reference"),
    )
    op.create_index("ix_invoices_tenant_created", "invoices", ["tenant_id", "created_at"])
    op.create_table(
        "invoice_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("description", sa.String(250), nullable=False),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit_price", sa.Numeric(14, 2), nullable=False),
        sa.Column("tax_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("line_total", sa.Numeric(14, 2), nullable=False),
        sa.CheckConstraint("position > 0", name="ck_invoice_items_position_positive"),
        sa.CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"),
        sa.CheckConstraint("unit_price >= 0", name="ck_invoice_items_unit_price_nonnegative"),
        sa.CheckConstraint("tax_amount >= 0", name="ck_invoice_items_tax_nonnegative"),
        sa.CheckConstraint("line_total >= 0", name="ck_invoice_items_total_nonnegative"),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], name="fk_invoice_items_invoice_id_invoices", ondelete="RESTRICT"),
        sa.UniqueConstraint("invoice_id", "position", name="uq_invoice_items_position"),
    )
    op.bulk_insert(
        sa.table(
            "tenants",
            sa.column("id", postgresql.UUID(as_uuid=True)),
            sa.column("name", sa.String()),
            sa.column("status", sa.String()),
        ),
        [{"id": DEFAULT_TENANT_ID, "name": "InvoiceGuard development tenant", "status": "active"}],
    )


def downgrade() -> None:
    op.drop_table("invoice_items")
    op.drop_index("ix_invoices_tenant_created", table_name="invoices")
    op.drop_table("invoices")
    op.drop_table("tenants")
