"""Invoice use cases, independent from HTTP and persistence details."""

from app.repositories.invoices import InvoiceRecord, InvoiceRepository
from app.schemas.invoice import InvoiceCreate, InvoiceList, InvoiceRead


class InvoiceService:
    def __init__(self, repository: InvoiceRepository) -> None:
        self._repository = repository

    def create(self, payload: InvoiceCreate) -> InvoiceRead:
        record = self._repository.create(payload)
        return InvoiceRead.model_validate(record)

    def get(self, invoice_id: str) -> InvoiceRead | None:
        record = self._repository.get(invoice_id)
        return InvoiceRead.model_validate(record) if record else None

    def list(self, page: int, page_size: int) -> InvoiceList:
        records, total = self._repository.list((page - 1) * page_size, page_size)
        return InvoiceList(
            items=[InvoiceRead.model_validate(record) for record in records],
            page=page,
            page_size=page_size,
            total=total,
        )
