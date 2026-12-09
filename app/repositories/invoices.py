"""Invoice repository contract and database-mapped result type."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import InvoiceModel
from app.core.errors import DatabaseUnavailableError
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
    """Raised when the database rejects a duplicate tenant/reference pair."""


class InvoiceRepository(Protocol):
    def create(self, payload: InvoiceCreate) -> InvoiceRecord: ...
    def get(self, invoice_id: str) -> InvoiceRecord | None: ...
    def list(self, offset: int, limit: int) -> tuple[list[InvoiceRecord], int]: ...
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
            created_at=invoice.created_at,
        )

    def create(self, payload: InvoiceCreate) -> InvoiceRecord:
        from decimal import ROUND_HALF_UP

        from sqlalchemy.exc import IntegrityError, OperationalError

        from app.db.models import DEFAULT_TENANT_ID, InvoiceItemModel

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
        invoice = InvoiceModel(
            tenant_id=DEFAULT_TENANT_ID,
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
        try:
            with self._session_factory.begin() as session:
                session.add(invoice)
                session.flush()
                record = self._to_record(invoice)
            return record
        except IntegrityError as exc:
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if constraint == "uq_invoices_tenant_reference":
                raise DuplicateInvoiceError("An invoice with this reference already exists.") from exc
            raise
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def get(self, invoice_id: str) -> InvoiceRecord | None:
        from uuid import UUID

        from sqlalchemy import select
        from sqlalchemy.exc import OperationalError

        from app.db.models import InvoiceModel

        try:
            parsed_id = UUID(invoice_id)
        except ValueError:
            return None
        try:
            with self._session_factory() as session:
                invoice = session.scalar(select(InvoiceModel).where(InvoiceModel.id == parsed_id))
                return self._to_record(invoice) if invoice else None
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def list(self, offset: int, limit: int) -> tuple[list[InvoiceRecord], int]:
        from sqlalchemy import func, select
        from sqlalchemy.exc import OperationalError

        from app.db.models import DEFAULT_TENANT_ID, InvoiceModel

        try:
            with self._session_factory() as session:
                total = session.scalar(
                    select(func.count()).select_from(InvoiceModel).where(
                        InvoiceModel.tenant_id == DEFAULT_TENANT_ID
                    )
                ) or 0
                invoices = session.scalars(
                    select(InvoiceModel)
                    .where(InvoiceModel.tenant_id == DEFAULT_TENANT_ID)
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
