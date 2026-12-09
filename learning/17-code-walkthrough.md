# Phase 2 code walkthrough

Line numbers below refer to the current Phase 2 implementation; confirm with `rg -n` after changes.

Current anchors: app assembly and readiness/errors are in `app/main.py`; routes in `app/api/v1.py`; nested schemas in `app/schemas/invoice.py`; PostgreSQL mappings in `app/db/models.py`; transactions in `app/repositories/invoices.py`; engine/session setup in `app/db/session.py`; Alembic revisions in `alembic/versions/`; database tests in `tests/test_database.py`.

| Responsibility | Source anchor |
|---|---|
| App assembly and error envelopes | `app/main.py:27`, `app/main.py:54`, `app/main.py:65`, `app/main.py:68` |
| Route dependency and invoice handlers | `app/api/v1.py:13`, `app/api/v1.py:30`, `app/api/v1.py:38`, `app/api/v1.py:47` |
| Invoice fields and total validation | `app/schemas/invoice.py:39`, `app/schemas/invoice.py:66` |
| Repository contract and SQLAlchemy implementation | `app/repositories/invoices.py:34`, `app/repositories/invoices.py:41`, `app/repositories/invoices.py:71`, `app/repositories/invoices.py:128`, `app/repositories/invoices.py:147` |
| Use-case layer | `app/services/invoices.py:11` |
| SQLAlchemy engine/session lifecycle | `app/db/session.py:9`, `app/db/session.py:21` |
| Typed relational mappings | `app/db/models.py:28`, `app/db/models.py:47`, `app/db/models.py:89` |
| Database integration tests | `tests/test_database.py:33`, `tests/test_database.py:43`, `tests/test_database.py:80` |
| Correlation middleware | `app/core/middleware.py:14` |
| API tests and client fixture | `tests/test_api.py:10`, `tests/test_api.py:34` |

## Request journey
1. `app/main.py` creates the FastAPI application, repository instance, middleware, routes, and error handlers.
2. `app/core/middleware.py` picks a valid incoming UUID request ID or generates one, then puts it on the response and access log.
3. `app/api/v1.py` binds HTTP method/path to handlers and obtains InvoiceService via `Depends`.
4. `app/schemas/invoice.py` validates nested request objects, decimal strings, and the computed total.
5. `app/services/invoices.py` coordinates the use case without knowing FastAPI or the concrete storage class.
6. `app/repositories/invoices.py` writes the invoice and items in one PostgreSQL transaction. A database unique constraint rejects duplicate tenant/reference pairs, including concurrent requests.
7. `InvoiceRead` serializes the dataclass to the response JSON.

## Phase 2 database request path

1. `create_app()` reads `DATABASE_URL`, creates an SQLAlchemy engine/session factory, and injects `SqlAlchemyInvoiceRepository`.
2. Route validates `InvoiceCreate` and calls `InvoiceService`.
3. The repository creates header/item ORM objects and enters `session_factory.begin()`.
4. `flush()` sends INSERTs while the transaction remains open and lets PostgreSQL apply constraints/return timestamps.
5. `_to_record()` maps persisted objects to the public response model.
6. Exiting the context commits; an exception (such as CHECK violation) rolls the whole unit back.

## Key design boundaries
- `InvoiceRepository` is a Python Protocol: structural contract for `create`, `get`, and `list`.
- `SqlAlchemyInvoiceRepository` writes durable PostgreSQL rows; there is no in-memory fallback.
- `app/db/session.py` owns the pooled Engine and Session factory; each repository operation gets a short-lived Session.
- `app/db/models.py` maps typed Python attributes to PostgreSQL UUID, NUMERIC, date, JSON and timestamp columns with named constraints.
- Alembic owns schema changes. App startup does not call `create_all()`.
- `InvoiceService` is the use case layer. Routes translate HTTP into service calls; repository translates calls into storage operations.
- `create_app(repository=...)` allows tests to create isolated app state.

## Financial rule
For every line: multiply Decimal quantity by Decimal unit price, round that extension to cents using `ROUND_HALF_UP`, then add the supplied Decimal tax amount. Sum lines and compare against submitted total. It is a documented demo rule, not a tax calculation system.

## Errors and request tracing
Validation errors return 422 with field locations. Missing invoices return 404. Duplicate reference returns 409. All error bodies include code, message, details, and request ID. Middleware logs method/path/status/duration with the same request ID. Unexpected exception text is not returned to the caller.

Database connectivity is checked by `/ready`, not `/health`. `/health` remains 200 while PostgreSQL is down; `/ready` returns 503. Database operation failures return standardized 503 errors.
