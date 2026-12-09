# Phase 1 code walkthrough

Line numbers below refer to the Phase 1 implementation; confirm with `rg -n` after changes.

Current anchors: application assembly and handlers are in `app/main.py`; invoice routes and injected service in `app/api/v1.py`; nested invoice schema and total rules in `app/schemas/invoice.py`; storage contract and volatile implementation in `app/repositories/invoices.py`; use cases in `app/services/invoices.py`; request IDs/logging in `app/core/middleware.py` and `app/core/logging.py`; API tests in `tests/test_api.py`.

| Responsibility | Source anchor |
|---|---|
| App assembly and error envelopes | `app/main.py:26`, `app/main.py:56`, `app/main.py:66` |
| Route dependency and invoice handlers | `app/api/v1.py:13`, `app/api/v1.py:30`, `app/api/v1.py:38`, `app/api/v1.py:47` |
| Invoice fields and total validation | `app/schemas/invoice.py:39`, `app/schemas/invoice.py:66` |
| Repository contract and temporary memory store | `app/repositories/invoices.py:30`, `app/repositories/invoices.py:36` |
| Use-case layer | `app/services/invoices.py:7` |
| Correlation middleware | `app/core/middleware.py:14` |
| API tests and client fixture | `tests/test_api.py:10`, `tests/test_api.py:34` |

## Request journey
1. `app/main.py` creates the FastAPI application, repository instance, middleware, routes, and error handlers.
2. `app/core/middleware.py` picks a valid incoming UUID request ID or generates one, then puts it on the response and access log.
3. `app/api/v1.py` binds HTTP method/path to handlers and obtains InvoiceService via `Depends`.
4. `app/schemas/invoice.py` validates nested request objects, decimal strings, and the computed total.
5. `app/services/invoices.py` coordinates the use case without knowing FastAPI or the concrete storage class.
6. `app/repositories/invoices.py` assigns UUID and UTC timestamp, prevents duplicate references in process memory, and returns the record.
7. `InvoiceRead` serializes the dataclass to the response JSON.

## Key design boundaries
- `InvoiceRepository` is a Python Protocol: structural contract for `create`, `get`, and `list`.
- `InMemoryInvoiceRepository` is explicitly temporary. Process restart loses data; it is not a durable queue or database.
- `InvoiceService` is the use case layer. Routes translate HTTP into service calls; repository translates calls into storage operations.
- `create_app(repository=...)` allows tests to create isolated app state.

## Financial rule
For every line: multiply Decimal quantity by Decimal unit price, round that extension to cents using `ROUND_HALF_UP`, then add the supplied Decimal tax amount. Sum lines and compare against submitted total. It is a documented demo rule, not a tax calculation system.

## Errors and request tracing
Validation errors return 422 with field locations. Missing invoices return 404. Duplicate reference returns 409. All error bodies include code, message, details, and request ID. Middleware logs method/path/status/duration with the same request ID. Unexpected exception text is not returned to the caller.
