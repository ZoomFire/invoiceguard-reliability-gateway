"""Invoice use cases, independent from HTTP and persistence details."""

from app.repositories.invoices import InvoiceRecord, InvoiceRepository
from uuid import UUID
from app.schemas.invoice import InvoiceCreate, InvoiceList, InvoiceRead
from app.services.idempotency import invoice_request_fingerprint


class InvoiceService:
    def __init__(self, repository: InvoiceRepository) -> None:
        self._repository = repository

    def create_idempotent(
        self,
        payload: InvoiceCreate,
        idempotency_key: str,
        *,
        correlation_id: str | None = None,
        mock_scenario: str | None = None,
        max_attempts: int = 5,
        tenant_id: UUID | None = None,
    ) -> tuple[InvoiceRead, bool]:
        """Create once for a key or return the original invoice on a replay."""
        fingerprint = invoice_request_fingerprint(payload)
        result = self._repository.create_idempotent(
            payload,
            idempotency_key,
            fingerprint,
            correlation_id=correlation_id,
            mock_scenario=mock_scenario,
            max_attempts=max_attempts,
            tenant_id=tenant_id,
        )
        return InvoiceRead.model_validate(result.record), result.replayed

    def get(self, invoice_id: str, tenant_id: UUID | None = None) -> InvoiceRead | None:
        record = self._repository.get(invoice_id, tenant_id)
        return InvoiceRead.model_validate(record) if record else None

    def list(self, page: int, page_size: int, tenant_id: UUID | None = None) -> InvoiceList:
        records, total = self._repository.list((page - 1) * page_size, page_size, tenant_id)
        return InvoiceList(
            items=[InvoiceRead.model_validate(record) for record in records],
            page=page,
            page_size=page_size,
            total=total,
        )
