# Python backend and FastAPI request lifecycle

## Analogy and beginner definition
A backend is like the office behind a reception desk. The web server receives visitors and directs each request; application code checks the form, applies business rules, and gets or saves information. In InvoiceGuard, Uvicorn accepts HTTP traffic and FastAPI routes it into Python functions.

## Why it exists
The browser cannot be trusted to enforce invoice rules or safely own shared data. A backend provides one place to validate requests, apply rules consistently, control access, and later persist records.

## Request flow

```text
Client -> DNS/host:port -> Uvicorn (ASGI server) -> FastAPI middleware
  -> route match -> JSON decode -> Pydantic validation
  -> InvoiceService business rules -> InvoiceRepository -> response model
  -> JSON encode + HTTP status/headers -> client
```

For `POST /api/v1/invoices`, a JSON body becomes Python/Pydantic objects (deserialization). FastAPI injects the service, the service asks the repository to create a record, and the response model is encoded as JSON (serialization). Invalid shapes stop at validation; invalid totals stop before repository storage.

## Core terms
- **Web server:** accepts and manages network/HTTP connections. Uvicorn is our ASGI server.
- **Application server/code:** runs application behavior. FastAPI routes and InvoiceService do that work.
- **Stateless HTTP:** each request is independently understandable; HTTP does not promise the server remembers a prior request. Persistent identity/state must be carried or stored explicitly.
- **ASGI:** Python interface for asynchronous web servers and applications. Unlike traditional WSGI, it supports async request handling and other async protocols.
- **Decorator:** Python syntax such as `@router.post(...)` that wraps/registers a function with route metadata.
- **Dependency injection:** a function receives a dependency from a framework/provider instead of constructing a concrete dependency itself. `Depends(get_invoice_service)` injects the app-scoped repository through the service.
- **Middleware:** code that runs around requests and responses. Ours assigns a correlation ID and logs request metadata.
- **OpenAPI/Swagger UI:** machine-readable API contract and an interactive browser interface generated from FastAPI routes and Pydantic schemas.
- **Lifespan:** startup/shutdown hooks for shared resources. This MVP logs startup/shutdown and disposes the PostgreSQL engine on shutdown. Connections open lazily when readiness or an API operation needs one.

## Why FastAPI here
FastAPI uses Python type hints and Pydantic validation and generates OpenAPI documentation. Flask is a smaller framework with fewer built-in conventions; Django supplies a broader integrated web stack; Express is a JavaScript/TypeScript server framework. Tradeoff: FastAPI's automatic validation/docs are convenient, while a full production app still needs deliberate security, persistence, monitoring, and operations.

## Separation of concerns in this code
- `app/api/`: HTTP paths, status codes and dependency wiring.
- `app/schemas/`: request/response data shape and input validation.
- `app/services/`: use cases and business decisions, independent of HTTP details.
- `app/repositories/`: persistence boundary and PostgreSQL implementation.
- `app/db/`: SQLAlchemy engine, typed mappings, and local libpq lookup configuration.
- `app/core/`: settings, logging, request context and shared error mapping.
- `app/main.py`: composition root that assembles the application.

The service has high cohesion because its methods implement invoice use cases. It is loosely coupled to storage through `InvoiceRepository` Protocol. The repository owns the SQLAlchemy transaction and translates mapped rows into the API's read model.

## Synchronous and asynchronous work
- **Synchronous/blocking:** a call waits and occupies its execution thread until it finishes.
- **Async/non-blocking I/O:** while one network/disk operation waits, the event loop can run another coroutine.
- **CPU-bound:** spends time calculating; async does not make CPU work run in parallel.
- **I/O-bound:** waits on network, disk, or a database; async can improve overlap when the libraries are async.
- **Concurrency:** multiple tasks make progress over overlapping periods. **Parallelism:** tasks execute at the same instant on multiple cores.
- **Coroutine:** an `async def` function's schedulable computation. `await` yields control while awaiting an async operation; the event loop coordinates ready coroutines.
- FastAPI runs ordinary `def` path operations in a thread pool so they do not block the event loop. An `async def` handler runs on the event loop; calling `time.sleep`, synchronous HTTP clients, or blocking database drivers directly inside it blocks other async tasks. Threads are useful around blocking I/O; processes/worker processes can use multiple CPU cores.

Run `python scripts/async_demo.py`. Its ordering shows two `asyncio.sleep` tasks can interleave, but `time.sleep` blocks the event-loop thread so the tasks run in sequence. This is a teaching demonstration, not a throughput benchmark; the delay is deliberately controlled and not a real provider measurement.

Observed output: the non-blocking example printed `A: start`, `B: start`, then both finished; the blocking example printed A start/finish before B start/finish. This supports the scheduling explanation only. The API routes themselves are synchronous `def` handlers, which FastAPI dispatches in its worker thread pool; the server is ASGI-capable, but this MVP does not claim async endpoint throughput.

## Testing vocabulary
- **Pytest** discovers test functions, runs them, and reports assertions that fail.
- An **assertion** expresses an expected result, such as `response.status_code == 201`.
- A **fixture** (our `client` fixture in `tests/test_api.py`) prepares an isolated TestClient/app for a test and yields it.
- **FastAPI TestClient** sends requests in process through the app's ASGI stack without binding a TCP port.
- These API tests integrate routing, validation, service and memory repository, but they are not PostgreSQL integration tests. A unit test would test a smaller component such as `InvoiceService` with a controlled fake repository.

## Common mistakes
- Treating client-side validation as trustworthy server validation.
- Calling blocking libraries directly inside async endpoints.
- Using `float` for financial arithmetic.
- Thinking `async` means parallel execution.
- Claiming persistence from an in-memory repository.

## Interview Q&A
The paragraph below is a **Phase 1 historical snapshot**, not current system documentation. InvoiceGuard later added PostgreSQL repositories, API-key authentication and a local mock-provider worker. For the current implementation, use [Phase 10 navigation](../interview/03-codebase-navigation.md) and the [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md). See [13-interview-questions.md](13-interview-questions.md) for the historical Phase 1 question set.

## Current implementation boundary
Routes remain synchronous `def` functions and FastAPI dispatches them to its thread pool, so synchronous Psycopg/SQLAlchemy operations do not block an async handler's event-loop thread. There is no async database driver. The PostgreSQL engine uses a bounded connection pool and `pool_pre_ping`.

## Revision summary
Uvicorn receives HTTP, FastAPI routes and validates it, service code applies rules, repository code stores/reads it in PostgreSQL, and FastAPI returns a typed response. Async helps when code awaits non-blocking I/O; it does not automatically speed up CPU work. PostgreSQL persistence now survives API restarts.
