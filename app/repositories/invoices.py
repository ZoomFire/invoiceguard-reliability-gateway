"""Invoice repository boundary and explicitly temporary in-memory storage."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Protocol
from uuid import uuid4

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
    created_at: datetime


class DuplicateInvoiceError(Exception):
    """Raised when a tenant/reference uniqueness rule is violated."""


class InvoiceRepository(Protocol):
    def create(self, payload: InvoiceCreate) -> InvoiceRecord: ...
    def get(self, invoice_id: str) -> InvoiceRecord | None: ...
    def list(self, offset: int, limit: int) -> tuple[list[InvoiceRecord], int]: ...


class InMemoryInvoiceRepository:
    """Temporary demo repository; data is lost when the process restarts."""

    def __init__(self) -> None:
        self._records: dict[str, InvoiceRecord] = {}
        self._references: set[str] = set()

    def create(self, payload: InvoiceCreate) -> InvoiceRecord:
        if payload.reference_number in self._references:
            raise DuplicateInvoiceError("An invoice with this reference already exists.")
        record = InvoiceRecord(
            id=str(uuid4()),
            reference_number=payload.reference_number,
            seller=payload.seller,
            buyer=payload.buyer,
            currency=payload.currency,
            issue_date=payload.issue_date,
            line_items=payload.line_items,
            total_amount=payload.total_amount,
            status="received",
            created_at=datetime.now(timezone.utc),
        )
        self._records[record.id] = record
        self._references.add(record.reference_number)
        return record

    def get(self, invoice_id: str) -> InvoiceRecord | None:
        return self._records.get(invoice_id)

    def list(self, offset: int, limit: int) -> tuple[list[InvoiceRecord], int]:
        ordered = sorted(self._records.values(), key=lambda item: item.created_at, reverse=True)
        return ordered[offset : offset + limit], len(ordered)
