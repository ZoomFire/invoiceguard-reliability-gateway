"""Persist explicit provider submission outcomes."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261209_04"
down_revision = "20261209_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "provider_submissions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("external_reference", sa.String(200), nullable=False),
        sa.Column("provider_invoice_id", sa.String(120), nullable=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("error_code", sa.String(40), nullable=True),
        sa.Column("message", sa.String(300), nullable=True),
        sa.Column("correlation_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('submitting','pending','accepted','rejected','validation_failed','uncertain')", name="ck_provider_submissions_status"),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], name="fk_provider_submissions_invoice_id_invoices", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invoice_id", "provider", name="uq_provider_submissions_invoice_provider"),
        sa.UniqueConstraint("provider", "external_reference", name="uq_provider_submissions_external_reference"),
    )


def downgrade() -> None:
    op.drop_table("provider_submissions")
