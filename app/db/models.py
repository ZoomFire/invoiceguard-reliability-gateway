"""Typed PostgreSQL mappings for the current invoice MVP."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Integer,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

DEFAULT_TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")


class TenantModel(Base):
    __tablename__ = "tenants"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'suspended')", name="ck_tenants_status"),
        UniqueConstraint("name", name="uq_tenants_name"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    invoices: Mapped[list["InvoiceModel"]] = relationship(back_populates="tenant", passive_deletes="all")


class InvoiceModel(Base):
    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint("tenant_id", "reference_number", name="uq_invoices_tenant_reference"),
        CheckConstraint("subtotal >= 0", name="ck_invoices_subtotal_nonnegative"),
        CheckConstraint("tax_amount >= 0", name="ck_invoices_tax_nonnegative"),
        CheckConstraint("total_amount >= 0", name="ck_invoices_total_nonnegative"),
        CheckConstraint("status IN ('received')", name="ck_invoices_status"),
        Index("ix_invoices_tenant_created", "tenant_id", text("created_at DESC"), "id"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("tenants.id", name="fk_invoices_tenant_id_tenants", ondelete="RESTRICT"),
        nullable=False,
    )
    reference_number: Mapped[str] = mapped_column(String(80), nullable=False)
    seller_name: Mapped[str] = mapped_column(String(120), nullable=False)
    seller_tax_id: Mapped[str | None] = mapped_column(String(40))
    seller_email: Mapped[str | None] = mapped_column(String(254))
    buyer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    buyer_tax_id: Mapped[str | None] = mapped_column(String(40))
    buyer_email: Mapped[str | None] = mapped_column(String(254))
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'received'"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    tenant: Mapped[TenantModel] = relationship(back_populates="invoices")
    items: Mapped[list["InvoiceItemModel"]] = relationship(
        back_populates="invoice", order_by="InvoiceItemModel.position", lazy="selectin", passive_deletes="all"
    )


class InvoiceItemModel(Base):
    __tablename__ = "invoice_items"
    __table_args__ = (
        UniqueConstraint("invoice_id", "position", name="uq_invoice_items_position"),
        CheckConstraint("position > 0", name="ck_invoice_items_position_positive"),
        CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_invoice_items_unit_price_nonnegative"),
        CheckConstraint("tax_amount >= 0", name="ck_invoice_items_tax_nonnegative"),
        CheckConstraint("line_total >= 0", name="ck_invoice_items_total_nonnegative"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    invoice_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("invoices.id", name="fk_invoice_items_invoice_id_invoices", ondelete="RESTRICT"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(250), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    invoice: Mapped[InvoiceModel] = relationship(back_populates="items")


class IdempotencyRecordModel(Base):
    """Durable request claim and stable reference to its creation response."""

    __tablename__ = "idempotency_records"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "operation", "idempotency_key", name="uq_idempotency_tenant_operation_key"
        ),
        CheckConstraint("state IN ('processing', 'completed')", name="ck_idempotency_state"),
        CheckConstraint(
            "(state = 'processing' AND invoice_id IS NULL AND response_status IS NULL AND completed_at IS NULL) "
            "OR (state = 'completed' AND invoice_id IS NOT NULL AND response_status = 201 AND completed_at IS NOT NULL)",
            name="ck_idempotency_completion_shape",
        ),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("tenants.id", name="fk_idempotency_tenant_id_tenants", ondelete="RESTRICT"),
        nullable=False,
    )
    operation: Mapped[str] = mapped_column(String(80), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    invoice_id: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("invoices.id", name="fk_idempotency_invoice_id_invoices", ondelete="RESTRICT"),
    )
    response_status: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProviderSubmissionModel(Base):
    """One explicit external side effect per invoice and provider."""

    __tablename__ = "provider_submissions"
    __table_args__ = (
        UniqueConstraint("invoice_id", "provider", name="uq_provider_submissions_invoice_provider"),
        UniqueConstraint("provider", "external_reference", name="uq_provider_submissions_external_reference"),
        CheckConstraint("status IN ('submitting','pending','accepted','rejected','validation_failed','uncertain')", name="ck_provider_submissions_status"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    invoice_id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), ForeignKey("invoices.id", name="fk_provider_submissions_invoice_id_invoices", ondelete="RESTRICT"), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    external_reference: Mapped[str] = mapped_column(String(200), nullable=False)
    provider_invoice_id: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(40))
    retry_after_seconds: Mapped[int | None] = mapped_column(Integer)
    message: Mapped[str | None] = mapped_column(String(300))
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
