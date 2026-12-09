"""Compare the InvoiceGuard pagination query plans in a rolled-back test transaction."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from app.core.config import get_settings
from app.db.models import DEFAULT_TENANT_ID
from app.db.session import create_database_engine


QUERY = """
SELECT id, reference_number, created_at
FROM invoices
WHERE tenant_id = :tenant_id
ORDER BY created_at DESC, id ASC
LIMIT 20
"""


def print_plan(connection, title: str) -> None:
    rows = connection.execute(
        text("EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + QUERY),
        {"tenant_id": DEFAULT_TENANT_ID},
    )
    print(f"\n{title}")
    for row in rows:
        print(row[0])


def main() -> None:
    settings = get_settings()
    if not settings.test_migration_database_url:
        raise RuntimeError("Configure the disposable test database first.")
    engine = create_database_engine(settings.test_migration_database_url)
    synthetic_row_count = 10_000
    created_at = datetime.now(timezone.utc)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                connection.execute(text("DROP INDEX ix_invoices_tenant_created"))
                connection.execute(
                    text(
                        """
                        INSERT INTO invoices
                            (id, tenant_id, reference_number, seller_name, buyer_name, currency,
                             issue_date, subtotal, tax_amount, total_amount, created_at, updated_at)
                        SELECT gen_random_uuid(), :tenant_id, 'INV-SYNTH-' || lpad(n::text, 5, '0'),
                               'Synthetic Seller', 'Synthetic Buyer', 'INR', CURRENT_DATE,
                               100.00, 18.00, 118.00,
                               :base_time - (n * INTERVAL '1 second'),
                               :base_time - (n * INTERVAL '1 second')
                        FROM generate_series(1, :row_count) AS n
                        """
                    ),
                    {"tenant_id": DEFAULT_TENANT_ID, "base_time": created_at, "row_count": synthetic_row_count},
                )
                connection.execute(text("ANALYZE invoices"))
                print_plan(connection, "Before composite pagination index")
                connection.execute(
                    text(
                        "CREATE INDEX ix_invoices_tenant_created "
                        "ON invoices (tenant_id, created_at DESC, id ASC)"
                    )
                )
                connection.execute(text("ANALYZE invoices"))
                print_plan(connection, "After composite pagination index")
            finally:
                transaction.rollback()
        print(f"Synthetic invoice rows rolled back: {synthetic_row_count}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
