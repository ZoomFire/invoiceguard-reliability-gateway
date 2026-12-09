# Phase 1 architecture

```text
Client
  | HTTP/JSON
Uvicorn (ASGI)
  -> FastAPI app / request ID middleware / standardized error handlers
  -> versioned route -> InvoiceService -> InvoiceRepository Protocol
  -> InMemoryInvoiceRepository (temporary, process-local)
  <- Pydantic response model -> JSON response + correlation header
```

The route handles HTTP concerns, the service coordinates the use case, schemas validate request/response data, and the repository abstracts storage. Phase 2 will replace process-local storage with PostgreSQL. There is currently no provider call, background worker, authentication, or frontend.
