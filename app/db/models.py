"""Typed PostgreSQL mappings for the current invoice MVP."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PostgreSQLUUID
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


class ApiKeyModel(Base):
    """Machine credential metadata; plaintext API keys are never persisted."""

    __tablename__ = "api_keys"
    __table_args__ = (
        UniqueConstraint("key_prefix", name="uq_api_keys_prefix"),
        CheckConstraint("status IN ('active','revoked')", name="ck_api_keys_status"),
        Index("ix_api_keys_tenant", "tenant_id"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(24), nullable=False)
    key_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    scopes: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'active'"))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WebhookIntegrationModel(Base):
    """Trusted provider account to tenant mapping for inbound mock events."""

    __tablename__ = "webhook_integrations"
    __table_args__ = (UniqueConstraint("provider", "provider_account_id", name="uq_webhook_integrations_account"),)

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_account_id: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class WebhookEventModel(Base):
    """Durable inbox record for authenticated provider events."""

    __tablename__ = "webhook_events"
    __table_args__ = (
        UniqueConstraint("provider", "provider_account_id", "provider_event_id", name="uq_webhook_events_provider_event"),
        CheckConstraint("status IN ('pending','processing','processed','retry_scheduled','failed')", name="ck_webhook_events_status"),
        Index("ix_webhook_events_eligible", "next_attempt_at", "received_at", postgresql_where=text("status IN ('pending','retry_scheduled')")),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_account_id: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_event_id: Mapped[str] = mapped_column(String(120), nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    external_reference: Mapped[str] = mapped_column(String(200), nullable=False)
    provider_status: Mapped[str] = mapped_column(String(32), nullable=False)
    event_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    payload_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default=text("'pending'"))
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("'0'"))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    error_category: Mapped[str | None] = mapped_column(String(48))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class InvoiceModel(Base):
    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint("tenant_id", "reference_number", name="uq_invoices_tenant_reference"),
        CheckConstraint("subtotal >= 0", name="ck_invoices_subtotal_nonnegative"),
        CheckConstraint("tax_amount >= 0", name="ck_invoices_tax_nonnegative"),
        CheckConstraint("total_amount >= 0", name="ck_invoices_total_nonnegative"),
        CheckConstraint("status IN ('received')", name="ck_invoices_status"),
        CheckConstraint(
            "processing_status IN ('received','queued','processing','provider_pending','retry_scheduled','submission_uncertain','reconciling','accepted','rejected','failed','manual_review')",
            name="ck_invoices_processing_status",
        ),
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
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False, server_default=text("'received'"))
    provider_event_revision: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("'0'"))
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
        CheckConstraint("status IN ('queued','submitting','pending','accepted','rejected','validation_failed','uncertain')", name="ck_provider_submissions_status"),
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


class ProcessingJobModel(Base):
    """Durable PostgreSQL work item with an expiring, fenced lease."""

    __tablename__ = "processing_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','processing','retry_scheduled','completed','dead_lettered','manual_review')",
            name="ck_processing_jobs_status",
        ),
        CheckConstraint("job_type IN ('submit_invoice','reconcile_submission')", name="ck_processing_jobs_type"),
        CheckConstraint("attempt_count >= 0 AND max_attempts > 0", name="ck_processing_jobs_attempts"),
        CheckConstraint("fencing_token >= 0", name="ck_processing_jobs_fencing_token"),
        CheckConstraint(
            "(status = 'processing' AND worker_id IS NOT NULL AND claim_token IS NOT NULL AND lease_expires_at IS NOT NULL) "
            "OR (status <> 'processing' AND worker_id IS NULL AND claim_token IS NULL AND lease_expires_at IS NULL)",
            name="ck_processing_jobs_lease_shape",
        ),
        UniqueConstraint("tenant_id", "dedupe_key", name="uq_processing_jobs_tenant_dedupe"),
        Index(
            "ix_processing_jobs_eligible",
            "scheduled_at",
            "created_at",
            "id",
            postgresql_where=text("status IN ('pending','retry_scheduled')"),
        ),
        Index(
            "ix_processing_jobs_expired_lease",
            "lease_expires_at",
            postgresql_where=text("status = 'processing'"),
        ),
        Index("ix_processing_jobs_invoice_created", "invoice_id", "created_at"),
        Index("ix_processing_jobs_status_created", "status", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("tenants.id", name="fk_processing_jobs_tenant_id_tenants", ondelete="RESTRICT"),
        nullable=False,
    )
    invoice_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("invoices.id", name="fk_processing_jobs_invoice_id_invoices", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_submission_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("provider_submissions.id", name="fk_processing_jobs_submission_id", ondelete="RESTRICT"),
        nullable=False,
    )
    dedupe_key: Mapped[str] = mapped_column(String(220), nullable=False)
    job_type: Mapped[str] = mapped_column(String(32), nullable=False, server_default=text("'submit_invoice'"))
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default=text("'pending'"))
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("'0'"))
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("'5'"))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    worker_id: Mapped[str | None] = mapped_column(String(120))
    claim_token: Mapped[UUID | None] = mapped_column(PostgreSQLUUID(as_uuid=True))
    fencing_token: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("'0'"))
    execution_stage: Mapped[str] = mapped_column(String(32), nullable=False, server_default=text("'not_started'"))
    mock_scenario: Mapped[str | None] = mapped_column(String(40))
    last_error_category: Mapped[str | None] = mapped_column(String(48))
    last_error_details: Mapped[str | None] = mapped_column(String(300))
    last_provider_status: Mapped[str | None] = mapped_column(String(32))
    safe_to_retry: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    recovery_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("'0'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditEventModel(Base):
    """Append-only, sanitized invoice/job lifecycle history."""

    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_events_invoice_time", "invoice_id", "occurred_at", "id"),
        Index("ix_audit_events_tenant_time", "tenant_id", "occurred_at"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("tenants.id", name="fk_audit_events_tenant_id_tenants", ondelete="RESTRICT"),
        nullable=False,
    )
    invoice_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("invoices.id", name="fk_audit_events_invoice_id_invoices", ondelete="RESTRICT"),
        nullable=False,
    )
    job_id: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("processing_jobs.id", name="fk_audit_events_job_id", ondelete="RESTRICT"),
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    from_state: Mapped[str | None] = mapped_column(String(32))
    to_state: Mapped[str | None] = mapped_column(String(32))
    actor_type: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(120))
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False)
    details: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class WorkerHeartbeatModel(Base):
    """Last observed state for one worker process identity."""

    __tablename__ = "worker_heartbeats"
    __table_args__ = (
        CheckConstraint("status IN ('idle','busy','stopping')", name="ck_worker_heartbeats_status"),
        Index("ix_worker_heartbeats_seen", "last_seen_at"),
    )

    worker_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    active_job_id: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("processing_jobs.id", name="fk_worker_heartbeats_job_id", ondelete="SET NULL"),
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
