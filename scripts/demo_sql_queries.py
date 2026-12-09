"""Run safe InvoiceGuard SELECT examples against the development database."""

from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import create_database_engine


QUERIES: list[tuple[str, str]] = [
    (
        "Filter, boolean predicates, order, limit and offset",
        """SELECT reference_number, currency, total_amount
           FROM invoices
           WHERE currency = 'INR' AND (status = 'received' OR status = 'failed')
           ORDER BY created_at DESC LIMIT 20 OFFSET 0""",
    ),
    (
        "Invoice and item INNER JOIN",
        """SELECT i.reference_number, item.position, item.description, item.line_total
           FROM invoices AS i INNER JOIN invoice_items AS item ON item.invoice_id = i.id
           ORDER BY i.created_at DESC, item.position""",
    ),
    (
        "Counts and monetary aggregates",
        """SELECT currency, COUNT(*) AS invoice_count, SUM(total_amount) AS sum_total,
                  AVG(total_amount) AS avg_total, MIN(total_amount) AS min_total,
                  MAX(total_amount) AS max_total
           FROM invoices GROUP BY currency HAVING COUNT(*) > 0""",
    ),
    (
        "DISTINCT currency values",
        "SELECT DISTINCT currency FROM invoices ORDER BY currency",
    ),
    (
        "Subquery against average invoice total",
        """SELECT reference_number, total_amount FROM invoices
           WHERE total_amount >= (SELECT AVG(total_amount) FROM invoices)""",
    ),
    (
        "Common table expression for latest invoices",
        """WITH recent AS (
               SELECT id, reference_number, total_amount FROM invoices
               ORDER BY created_at DESC LIMIT 10
           ) SELECT reference_number, total_amount FROM recent ORDER BY reference_number""",
    ),
]


def main() -> None:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("Set DATABASE_URL in .env.")
    engine = create_database_engine(settings.database_url)
    try:
        with engine.connect() as connection:
            for label, query in QUERIES:
                print(f"\n{label}")
                rows = connection.execute(text(query)).mappings().all()
                for row in rows:
                    print(dict(row))
                if not rows:
                    print("(0 rows)")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
