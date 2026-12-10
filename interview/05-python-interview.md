# Python backend interview

## In this codebase

Python code uses type hints, dataclasses (`app/repositories/invoices.py` records), `Protocol` interfaces (`app/providers/contracts.py`), context-managed SQLAlchemy transactions, and exceptions for classified failures. The API route/service is synchronous; webhook receipt is `async` because it reads the request body asynchronously. The worker is a separate process and uses synchronous HTTPX.

## Python concept map using the repository

- **Values/collections:** invoice lines are lists; scopes are immutable `frozenset`s; normalized payloads and ORM fields use dictionaries/objects. A tuple is useful for fixed pairs such as `(record, replayed)` returned by a service.
- **Classes/objects:** `InvoiceWorker` stores collaborators and runtime policy; each worker instance has its own ID and injected repositories/provider.
- **Inheritance vs composition:** the HTTPX provider adapter does not need to inherit from a base provider; it satisfies the `EInvoiceProvider` protocol. The worker composes provider and repository collaborators.
- **Generics:** `sessionmaker[Session]`, `list[InvoiceLineCreate]` and `tuple[A, B]` express element/value types to Pyright.
- **Abstract class vs Protocol:** no abstract provider base class is required; the protocol is structural. Abstract classes fit when shared implementation/state or runtime inheritance checks are needed.
- **Context manager:** `with self._session_factory.begin()` scopes commit/rollback; `with session_factory()` scopes a DB session.
- **Exceptions:** database/validation/provider errors are mapped at boundaries; `SubmissionOutcomeUncertain` carries a persisted record for client recovery.
- **Iterator/generator:** fixtures yield a configured database/client then tear it down; this is a generator fixture in `tests/conftest.py`.
- **Modules/packages:** `app/core`, `app/repositories`, `app/providers` separate cross-cutting concerns, persistence, and external adapters.
- **Environment/dependencies:** `.venv`, `pyproject.toml`, lockfiles, and settings provide repeatable dependencies/configuration; secrets stay out of source control.
- **Logging:** structured request IDs and error categories aid correlation; raw API/idempotency credentials must not be logged.
- **Async/event loop:** webhook body read is async; ordinary route handlers and worker use synchronous SQLAlchemy/HTTPX. Avoid blocking I/O in an async coroutine unless run in a thread pool.
- **Threads/processes/GIL:** integration tests run HTTP services in test threads; API/worker are separately runnable OS processes. Threads overlap I/O; processes add isolation/CPU parallelism at added resource cost.

## Interview answer: why `Protocol` for the provider?

**English:** “The provider contract lets worker logic depend on operations and result types rather than a concrete HTTP client. That makes the mock adapter replaceable and lets tests inject controlled implementations. It is structural typing, so an implementation need not inherit from a base class. The limitation is that typing alone does not prove wire-level compatibility; that needs provider contract tests.”

**Hinglish:** Worker ko sirf `submit_invoice` aur `get_status` behavior chahiye. Protocol boundary same shape demand karti hai, implementation ko hard-code nahi. Lekin external API ka actual JSON contract tests se verify karna hota hai.

## Practice

Read [contracts.py](../app/providers/contracts.py#L61) and [worker.py](../app/worker.py#L59). Explain why `ProviderTimeout(accepted_may_have_occurred=True)` must not be treated like an ordinary safe-to-repeat error. Then implement an in-memory fake satisfying `EInvoiceProvider` in a scratch test without editing production code.
