"""Invoice repository contract and database-mapped result type."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Protocol
from uuid import UUID, uuid4

from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import DatabaseUnavailableError, IdempotencyKeyReuseError
from app.db.models import (
    DEFAULT_TENANT_ID,
    AuditEventModel,
    IdempotencyRecordModel,
    InvoiceModel,
    ProcessingJobModel,
    ProviderSubmissionModel,
)
from app.schemas.invoice import InvoiceCreate, InvoiceLineCreate, Party


@dataclass(frozen=True)
class InvoiceRecord:
    id: str
    reference_number: str
    seller: Party
    buyer: Party
    currency: str
    issue_date: date
    line_items: list[InvoiceLineCreate]
    total_amount: Decimal
    status: str
    processing_status: str
    created_at: datetime


@dataclass(frozen=True)
class IdempotentInvoiceResult:
    record: InvoiceRecord
    replayed: bool


class DuplicateInvoiceError(Exception):
    """Raised when the database rejects a duplicate tenant/reference pair."""


class InvoiceRepository(Protocol):
    def create_idempotent(
        self, payload: InvoiceCreate, idempotency_key: str, fingerprint: str,
        *, correlation_id: str | None = None, mock_scenario: str | None = None, max_attempts: int = 5,
        tenant_id: UUID | None = None,
    ) -> IdempotentInvoiceResult: ...
    def get(self, invoice_id: str, tenant_id: UUID | None = None) -> InvoiceRecord | None: ...
    def list(self, offset: int, limit: int, tenant_id: UUID | None = None) -> tuple[list[InvoiceRecord], int]: ...
    def check_ready(self) -> bool: ...


class SqlAlchemyInvoiceRepository:
    """PostgreSQL repository; each use case owns its database session/transaction."""

    def __init__(self, engine: Engine, session_factory: sessionmaker[Session]) -> None:
        self._engine = engine
        self._session_factory = session_factory

    @staticmethod
    def _to_record(invoice: InvoiceModel) -> InvoiceRecord:
        return InvoiceRecord(
            id=str(invoice.id),
            reference_number=invoice.reference_number,
            seller=Party(name=invoice.seller_name, tax_id=invoice.seller_tax_id, email=invoice.seller_email),
            buyer=Party(name=invoice.buyer_name, tax_id=invoice.buyer_tax_id, email=invoice.buyer_email),
            currency=invoice.currency,
            issue_date=invoice.issue_date,
            line_items=[
                InvoiceLineCreate(
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    tax_amount=item.tax_amount,
                )
                for item in invoice.items
            ],
            total_amount=invoice.total_amount,
            status=invoice.status,
            processing_status=invoice.processing_status,
            created_at=invoice.created_at,
        )

    @staticmethod
    def _new_invoice(payload: InvoiceCreate, tenant_id: UUID) -> InvoiceModel:
        from decimal import ROUND_HALF_UP

        from app.db.models import InvoiceItemModel

        cent = Decimal("0.01")
        items = []
        for position, line in enumerate(payload.line_items, start=1):
            line_total = (line.quantity * line.unit_price).quantize(cent, rounding=ROUND_HALF_UP)
            line_total += line.tax_amount
            items.append(
                InvoiceItemModel(
                    position=position,
                    description=line.description,
                    quantity=line.quantity,
                    unit_price=line.unit_price,
                    tax_amount=line.tax_amount,
                    line_total=line_total,
                )
            )
        subtotal = sum(
            ((line.quantity * line.unit_price).quantize(cent, rounding=ROUND_HALF_UP) for line in payload.line_items),
            start=Decimal("0.00"),
        )
        tax_total = sum((line.tax_amount for line in payload.line_items), start=Decimal("0.00"))
        return InvoiceModel(
            tenant_id=tenant_id,
            reference_number=payload.reference_number,
            seller_name=payload.seller.name,
            seller_tax_id=payload.seller.tax_id,
            seller_email=payload.seller.email,
            buyer_name=payload.buyer.name,
            buyer_tax_id=payload.buyer.tax_id,
            buyer_email=payload.buyer.email,
            currency=payload.currency,
            issue_date=payload.issue_date,
            subtotal=subtotal,
            tax_amount=tax_total,
            total_amount=payload.total_amount,
            items=items,
        )

    def create_idempotent(
        self,
        payload: InvoiceCreate,
        idempotency_key: str,
        fingerprint: str,
        tenant_id: UUID | None = None,
        *,
        correlation_id: str | None = None,
        mock_scenario: str | None = None,
        max_attempts: int = 5,
    ) -> IdempotentInvoiceResult:
        """Claim a scoped key and persist its invoice atomically.

        PostgreSQL's unique constraint serializes competing INSERT ... ON
        CONFLICT statements. The claim, invoice, items, and completion update
        commit together, so a crash cannot leave a durable stuck claim.
        """
        from sqlalchemy.exc import IntegrityError, OperationalError

        operation = "invoice.create.v1"
        tenant_id = tenant_id or DEFAULT_TENANT_ID
        correlation_id = correlation_id or str(uuid4())
        try:
            with self._session_factory.begin() as session:
                claim_id = session.execute(
                    pg_insert(IdempotencyRecordModel)
                    .values(
                        tenant_id=tenant_id,
                        operation=operation,
                        idempotency_key=idempotency_key,
                        request_fingerprint=fingerprint,
                        state="processing",
                    )
                    .on_conflict_do_nothing(constraint="uq_idempotency_tenant_operation_key")
                    .returning(IdempotencyRecordModel.id)
                ).scalar_one_or_none()

                if claim_id is None:
                    existing = session.scalar(
                        select(IdempotencyRecordModel).where(
                            IdempotencyRecordModel.tenant_id == tenant_id,
                            IdempotencyRecordModel.operation == operation,
                            IdempotencyRecordModel.idempotency_key == idempotency_key,
                        )
                    )
                    if existing is None:
                        raise RuntimeError("Conflicting idempotency record was not visible after conflict resolution.")
                    if existing.request_fingerprint != fingerprint:
                        raise IdempotencyKeyReuseError(
                            "This Idempotency-Key was already used with different invoice data."
                        )
                    if existing.state != "completed" or existing.invoice_id is None:
                        raise RuntimeError("A committed idempotency record is incomplete.")
                    invoice = session.scalar(
                        select(InvoiceModel).where(
                            InvoiceModel.id == existing.invoice_id,
                            InvoiceModel.tenant_id == tenant_id,
                        )
                    )
                    if invoice is None:
                        raise RuntimeError("The completed idempotency record has no scoped invoice response.")
                    return IdempotentInvoiceResult(record=self._to_record(invoice), replayed=True)

                invoice = self._new_invoice(payload, tenant_id)
                invoice.processing_status = "queued"
                session.add(invoice)
                session.flush()
                submission_id = uuid4()
                submission = ProviderSubmissionModel(
                    id=submission_id,
                    invoice_id=invoice.id,
                    provider="mock_marmin",
                    external_reference=f"invoiceguard:{invoice.id}",
                    status="queued",
                    correlation_id=correlation_id,
                )
                session.add(submission)
                session.flush()
                job = self._new_processing_job(
                    tenant_id=tenant_id,
                    invoice=invoice,
                    submission=submission,
                    correlation_id=correlation_id,
                    mock_scenario=mock_scenario,
                    max_attempts=max_attempts,
                )
                session.add(job)
                session.flush()
                session.add(
                    AuditEventModel(
                        tenant_id=tenant_id,
                        invoice_id=invoice.id,
                        job_id=job.id,
                        event_type="invoice.queued",
                        from_state="received",
                        to_state="queued",
                        actor_type="api",
                        actor_id=None,
                        correlation_id=correlation_id,
                        details={"job_type": "submit_invoice"},
                    )
                )
                claim = session.get(IdempotencyRecordModel, claim_id)
                if claim is None:
                    raise RuntimeError("New idempotency record could not be loaded in its transaction.")
                claim.invoice_id = invoice.id
                claim.response_status = 201
                claim.state = "completed"
                claim.completed_at = datetime.now(timezone.utc)
                result = IdempotentInvoiceResult(record=self._to_record(invoice), replayed=False)
            return result
        except IntegrityError as exc:
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if constraint == "uq_invoices_tenant_reference":
                raise DuplicateInvoiceError("An invoice with this reference already exists.") from exc
            raise
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    @staticmethod
    def _new_processing_job(
        *,
        tenant_id: UUID,
        invoice: InvoiceModel,
        submission: ProviderSubmissionModel,
        correlation_id: str,
        mock_scenario: str | None,
        max_attempts: int,
    ) -> ProcessingJobModel:
        del correlation_id  # Correlation is persisted on the submission and initial audit event.
        return ProcessingJobModel(
            id=uuid4(),
            tenant_id=tenant_id,
            invoice_id=invoice.id,
            provider_submission_id=submission.id,
            dedupe_key=f"submit-invoice:{invoice.id}",
            job_type="submit_invoice",
            status="pending",
            max_attempts=max_attempts,
            mock_scenario=mock_scenario,
        )

    def get(self, invoice_id: str, tenant_id: UUID | None = None) -> InvoiceRecord | None:
        from uuid import UUID

        from sqlalchemy import select
        from sqlalchemy.exc import OperationalError
        tenant_id = tenant_id or DEFAULT_TENANT_ID

        try:
            parsed_id = UUID(invoice_id)
        except ValueError:
            return None
        try:
            with self._session_factory() as session:
                invoice = session.scalar(
                    select(InvoiceModel).where(
                        InvoiceModel.id == parsed_id,
                        InvoiceModel.tenant_id == tenant_id,
                    )
                )
                return self._to_record(invoice) if invoice else None
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def list(self, offset: int, limit: int, tenant_id: UUID | None = None) -> tuple[list[InvoiceRecord], int]:
        from sqlalchemy import func, select
        from sqlalchemy.exc import OperationalError

        from app.db.models import InvoiceModel
        tenant_id = tenant_id or DEFAULT_TENANT_ID

        try:
            with self._session_factory() as session:
                total = session.scalar(
                    select(func.count()).select_from(InvoiceModel).where(
                        InvoiceModel.tenant_id == tenant_id
                    )
                ) or 0
                invoices = session.scalars(
                    select(InvoiceModel)
                    .where(InvoiceModel.tenant_id == tenant_id)
                    .order_by(InvoiceModel.created_at.desc(), InvoiceModel.id)
                    .offset(offset)
                    .limit(limit)
                ).all()
                return [self._to_record(invoice) for invoice in invoices], total
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def check_ready(self) -> bool:
        from sqlalchemy import text
        from sqlalchemy.exc import SQLAlchemyError

        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False
