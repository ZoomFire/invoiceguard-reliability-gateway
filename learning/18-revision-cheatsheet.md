# Phase 1 revision cheatsheet

- Client → DNS/network → Uvicorn ASGI server → FastAPI middleware/router → schema validation → service → repository → response serialization.
- FastAPI/Pydantic validates shape; service/model validation enforces business rules.
- `GET` is safe/idempotent; `POST` is generally neither; `PUT` is idempotent by HTTP semantics.
- `201` means created; `202` means accepted for later processing; `422` means parsed request failed validation; `409` means state conflict.
- `Decimal` plus explicit rounding is appropriate for demo money calculations; float is approximate binary arithmetic.
- Async helps I/O overlap only when awaited operations are non-blocking. Blocking calls stall the event loop.
- Repository interface hides storage implementation; current memory store loses all data on restart.
- Request ID links client response and structured access log.
- Swagger UI: `/docs`; OpenAPI JSON: `/openapi.json`.
- No authentication, PostgreSQL, provider adapter, background jobs, or tax compliance in Phase 1.
