# InvoiceGuard backend and database revision cheatsheet

- Client → DNS/network → Uvicorn ASGI server → FastAPI middleware/router → schema validation → service → repository → response serialization.
- FastAPI/Pydantic validates shape; service/model validation enforces business rules.
- `GET` is safe/idempotent; `POST` is generally neither; `PUT` is idempotent by HTTP semantics.
- `201` means created; `202` means accepted for later processing; `422` means parsed request failed validation; `409` means state conflict.
- `Decimal` plus explicit rounding is appropriate for demo money calculations; float is approximate binary arithmetic.
- Async helps I/O overlap only when awaited operations are non-blocking. Blocking calls stall the event loop.
- Repository interface hides storage implementation; PostgreSQL holds durable invoices/items.
- Request ID links client response and structured access log.
- Swagger UI: `/docs`; OpenAPI JSON: `/openapi.json`.
- Invoice + items are one SQLAlchemy transaction; flush is not commit. A failure rolls both rows back.
- Alembic revisions `20261209_01` and `_02` own the database schema; app startup never calls `create_all()`.
- Database checks include unique `(tenant_id, reference_number)`, foreign keys with RESTRICT, and NUMERIC money.
- Default PostgreSQL isolation is Read Committed; repeatable read keeps a transaction snapshot.
- Runtime role can DML; separate owner role applies migrations. Dev and test databases have separate URLs.
- No tenant auth, durable processing jobs, provider adapter, dashboard, or tax compliance yet.
