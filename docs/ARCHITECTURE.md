# InvoiceGuard architecture — Phase 2

```text
Client
  | HTTP/JSON
Uvicorn (ASGI)
  -> FastAPI app / request ID middleware / standardized error handlers
  -> versioned sync route (FastAPI thread pool)
  -> Pydantic validation -> InvoiceService
  -> InvoiceRepository Protocol
  -> SQLAlchemy session/transaction -> PostgreSQL
       tenants -> invoices -> invoice_items
  <- Pydantic response model <- SQLAlchemy result
  <- JSON response + correlation header
```

The route handles HTTP concerns, the service coordinates the use case, schemas validate request/response data, and the repository abstracts storage. `SessionFactory.begin()` writes one invoice and its items in one transaction. Alembic owns schema changes; the API never creates tables at startup. Dev and test databases use separate credentials. The migration owner changes schema; the runtime role can perform DML only. There is currently no provider call, background worker, authentication, or frontend. All current requests use a seeded development tenant.
