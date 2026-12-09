"""Show one failed invoice-item write rolling back its invoice header."""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.db.models import DEFAULT_TENANT_ID, InvoiceItemModel, InvoiceModel
from app.db.session import create_database_engine, create_session_factory


def main() -> None:
    settings = get_settings()
    if not settings.test_migration_database_url:
        raise RuntimeError("Configure the dedicated TEST_MIGRATION_DATABASE_URL first.")
    engine = create_database_engine(settings.test_migration_database_url)
    factory = create_session_factory(engine)
    reference = "INV-ROLLBACK-DEMO"
    try:
        with factory() as session:
            before = session.scalar(
                select(func.count()).select_from(InvoiceModel).where(InvoiceModel.reference_number == reference)
            )
        print(f"matching invoice rows before: {before}")

        invoice = InvoiceModel(
            tenant_id=DEFAULT_TENANT_ID,
            reference_number=reference,
            seller_name="Demo Seller",
            buyer_name="Demo Buyer",
            currency="INR",
            issue_date=date(2026, 12, 9),
            subtotal=Decimal("10.00"),
            tax_amount=Decimal("0.00"),
            total_amount=Decimal("10.00"),
        )
        try:
            with factory.begin() as session:
                session.add(invoice)
                session.flush()  # Header exists inside the open transaction only.
                session.add(
                    InvoiceItemModel(
                        invoice_id=invoice.id,
                        position=1,
                        description="Invalid zero-quantity line",
                        quantity=Decimal("0.000"),
                        unit_price=Decimal("10.00"),
                        tax_amount=Decimal("0.00"),
                        line_total=Decimal("0.00"),
                    )
                )
                session.flush()  # PostgreSQL CHECK constraint deliberately fails here.
        except IntegrityError as exc:
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "unknown")
            print(f"expected failure: PostgreSQL rejected the line item ({constraint})")

        with factory() as session:
            after = session.scalar(
                select(func.count()).select_from(InvoiceModel).where(InvoiceModel.reference_number == reference)
            )
        print(f"matching invoice rows after rollback: {after}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
