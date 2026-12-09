"""Submission record repository and orchestration service."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol, cast
from uuid import uuid4

from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ConflictError, DatabaseUnavailableError
from app.db.models import DEFAULT_TENANT_ID, InvoiceModel, ProviderSubmissionModel
from app.providers.contracts import EInvoiceProvider, InvoiceSubmission, ProviderResult
from app.repositories.invoices import InvoiceRepository

SubmissionState = Literal["queued", "submitting", "pending", "accepted", "rejected", "validation_failed", "uncertain"]


@dataclass(frozen=True)
class ProviderSubmissionRecord:
    id: str
    invoice_id: str
    provider: str
    external_reference: str
    provider_invoice_id: str | None
    status: SubmissionState
    error_code: str | None
    retry_after_seconds: int | None
    message: str | None
    correlation_id: str
    created_at: datetime
    updated_at: datetime


class ProviderSubmissionRepository(Protocol):
    def start(self, invoice_id: str, provider: str, correlation_id: str) -> tuple[ProviderSubmissionRecord | None, bool]: ...
    def finish(self, submission_id: str, result: ProviderResult, error_code: str | None = None, message: str | None = None) -> ProviderSubmissionRecord: ...
    def get(self, submission_id: str) -> ProviderSubmissionRecord | None: ...
    def update_status(self, submission_id: str, result: ProviderResult) -> ProviderSubmissionRecord: ...


class SqlAlchemyProviderSubmissionRepository:
    def __init__(self, engine: Engine, session_factory: sessionmaker[Session]) -> None:
        self._engine = engine
        self._session_factory = session_factory

    @staticmethod
    def _record(row: ProviderSubmissionModel) -> ProviderSubmissionRecord:
        return ProviderSubmissionRecord(
            id=str(row.id), invoice_id=str(row.invoice_id), provider=row.provider,
            external_reference=row.external_reference, provider_invoice_id=row.provider_invoice_id,
            status=cast(SubmissionState, row.status), error_code=row.error_code,
            retry_after_seconds=row.retry_after_seconds, message=row.message,
            correlation_id=row.correlation_id, created_at=row.created_at, updated_at=row.updated_at,
        )

    def start(self, invoice_id: str, provider: str, correlation_id: str) -> tuple[ProviderSubmissionRecord | None, bool]:
        from uuid import UUID as ParseUUID
        try:
            parsed_invoice = ParseUUID(invoice_id)
        except ValueError:
            return None, False
        try:
            with self._session_factory.begin() as session:
                invoice = session.scalar(select(InvoiceModel).where(InvoiceModel.id == parsed_invoice, InvoiceModel.tenant_id == DEFAULT_TENANT_ID))
                if invoice is None:
                    return None, False
                proposed_id = uuid4()
                inserted = session.execute(pg_insert(ProviderSubmissionModel).values(
                    id=proposed_id,
                    invoice_id=parsed_invoice, provider=provider,
                    external_reference=f"invoiceguard:{invoice.id}", status="submitting",
                    correlation_id=correlation_id,
                ).on_conflict_do_nothing(constraint="uq_provider_submissions_invoice_provider").returning(ProviderSubmissionModel.id)).scalar_one_or_none()
                row = session.scalar(select(ProviderSubmissionModel).where(
                    ProviderSubmissionModel.invoice_id == parsed_invoice,
                    ProviderSubmissionModel.provider == provider,
                ))
                if row is None:
                    raise RuntimeError("Submission was neither inserted nor visible after conflict resolution.")
                return self._record(row), inserted is not None
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def finish(self, submission_id: str, result: ProviderResult, error_code: str | None = None, message: str | None = None) -> ProviderSubmissionRecord:
        return self._update(submission_id, result, error_code, message)

    def update_status(self, submission_id: str, result: ProviderResult) -> ProviderSubmissionRecord:
        return self._update(submission_id, result, None, result.message)

    def _update(self, submission_id: str, result: ProviderResult, error_code: str | None, message: str | None) -> ProviderSubmissionRecord:
        from uuid import UUID as ParseUUID
        try:
            parsed = ParseUUID(submission_id)
        except ValueError:
            raise LookupError from None
        try:
            with self._session_factory.begin() as session:
                row = session.scalar(select(ProviderSubmissionModel).join(InvoiceModel).where(
                    ProviderSubmissionModel.id == parsed,
                    InvoiceModel.tenant_id == DEFAULT_TENANT_ID,
                ))
                if row is None:
                    raise LookupError
                row.provider_invoice_id = result.provider_invoice_id or row.provider_invoice_id
                row.status = result.status
                row.error_code = error_code
                row.message = message
                row.retry_after_seconds = result.retry_after_seconds
                session.flush()
                return self._record(row)
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def get(self, submission_id: str) -> ProviderSubmissionRecord | None:
        from uuid import UUID as ParseUUID
        try:
            parsed = ParseUUID(submission_id)
        except ValueError:
            return None
        try:
            with self._session_factory() as session:
                row = session.scalar(select(ProviderSubmissionModel).join(InvoiceModel).where(
                    ProviderSubmissionModel.id == parsed,
                    InvoiceModel.tenant_id == DEFAULT_TENANT_ID,
                ))
                return self._record(row) if row else None
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc


class ProviderSubmissionService:
    def __init__(self, repository: ProviderSubmissionRepository, invoice_repository: InvoiceRepository, provider: EInvoiceProvider) -> None:
        self._repository = repository
        self._invoice_repository = invoice_repository
        self._provider = provider

    def submit(self, invoice_id: str, correlation_id: str, scenario: str | None = None) -> tuple[ProviderSubmissionRecord | None, bool]:
        record, created = self._repository.start(invoice_id, self._provider.name, correlation_id)
        if record is None:
            return None, False
        if not created:
            if record.status == "submitting":
                raise ConflictError("Submission is already in progress; query its status before taking further action.")
            return record, False
        invoice = self._invoice_repository.get(invoice_id)
        if invoice is None:
            return None, False
        submission = InvoiceSubmission(
            external_reference=record.external_reference, invoice_id=invoice.id,
            reference_number=invoice.reference_number, currency=invoice.currency,
            total_amount=str(invoice.total_amount),
        )
        from app.providers.contracts import ProviderError, ProviderProtocolError, ProviderTimeout, ProviderUnavailable
        try:
            result = self._provider.submit_invoice(submission, correlation_id=correlation_id, scenario=scenario)
        except ProviderTimeout as exc:
            result = ProviderResult(self._provider.name, record.external_reference, None, "uncertain", str(exc))
            updated = self._repository.finish(record.id, result, "timeout", str(exc))
            raise SubmissionOutcomeUncertain(updated, str(exc)) from exc
        except ProviderUnavailable as exc:
            result = ProviderResult(self._provider.name, record.external_reference, None, "uncertain", str(exc))
            updated = self._repository.finish(record.id, result, "unavailable", str(exc))
            return updated, True
        except ProviderProtocolError as exc:
            result = ProviderResult(self._provider.name, record.external_reference, None, "uncertain", str(exc))
            updated = self._repository.finish(record.id, result, "malformed_response", str(exc))
            raise SubmissionOutcomeUncertain(updated, str(exc)) from exc
        except ProviderError as exc:
            normalized_status = "validation_failed" if exc.status_code == 422 else "rejected"
            message = str(exc)
            if exc.retry_after_seconds is not None:
                message += f" Retry-After: {exc.retry_after_seconds} seconds."
            result = ProviderResult(self._provider.name, record.external_reference, None, normalized_status, message, exc.retry_after_seconds)
            updated = self._repository.finish(record.id, result, f"http_{exc.status_code or 'error'}", message)
            return updated, True
        return self._repository.finish(record.id, result), True

    def refresh(self, submission_id: str, correlation_id: str) -> ProviderSubmissionRecord | None:
        record = self._repository.get(submission_id)
        if record is None:
            return None
        result = self._provider.get_status(record.external_reference, correlation_id=correlation_id)
        return self._repository.update_status(record.id, result)


class SubmissionOutcomeUncertain(Exception):
    def __init__(self, record: ProviderSubmissionRecord, message: str) -> None:
        self.record = record
        self.message = message
        super().__init__(message)
