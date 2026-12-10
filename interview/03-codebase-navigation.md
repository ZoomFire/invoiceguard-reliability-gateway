# Codebase navigation guide

## Fast paths during an interview

| If asked about… | Open… | Main responsibility |
|---|---|---|
| REST endpoints and validation | [app/api/v1.py](../app/api/v1.py#L126) | Route declarations, auth scope dependencies, response models |
| App lifecycle/errors/static React | [app/main.py](../app/main.py#L38) | Dependency composition, middleware, lifecycle, exception handlers |
| Invoice contract / decimal validation | [app/schemas/invoice.py](../app/schemas/invoice.py) | Pydantic request/response validation |
| API keys and scopes | [app/core/auth.py](../app/core/auth.py#L33) | Key issuance, digest persistence, authentication, authorization |
| Request fingerprint | [app/services/idempotency.py](../app/services/idempotency.py#L15) | Canonical representation and SHA-256 fingerprint |
| Invoice use case | [app/services/invoices.py](../app/services/invoices.py#L13) | Orchestrates create/replay and maps domain errors |
| Atomic PostgreSQL write | [app/repositories/invoices.py](../app/repositories/invoices.py#L135) | Unique claim plus invoice/items/submission/job/audit in one transaction |
| Tables and constraints | [app/db/models.py](../app/db/models.py#L30) | SQLAlchemy ORM schema |
| Schema history | [alembic/versions](../alembic/versions/) | Seven forward migrations through current revision 07 |
| Job lease/fencing | [app/repositories/jobs.py](../app/repositories/jobs.py#L349) | Concurrent job claim and conditional state transitions |
| Provider contract and HTTP | [app/providers/contracts.py](../app/providers/contracts.py#L61), [mock_marmin.py](../app/providers/mock_marmin.py#L19) | Adapter boundary and local HTTP implementation |
| Retry/reconciliation | [app/worker.py](../app/worker.py#L90) | One job execution, result classification and scheduling |
| Webhook receipt/processing | [app/api/v1.py](../app/api/v1.py#L126), [webhooks.py](../app/repositories/webhooks.py#L31) | Verify callback, persist/deduplicate, then process inbox event |
| Mock external service | [mock_provider/main.py](../mock_provider/main.py#L67) | Independent FastAPI process backed by SQLite |
| Frontend API boundary | [web/src/api.ts](../web/src/api.ts) | Typed browser HTTP calls |
| Frontend routes/shell | [web/src/main.tsx](../web/src/main.tsx) | Public/workspace route composition and gating |
| Workspace operations | [WorkspacePages.tsx](../web/src/pages/WorkspacePages.tsx) | Invoice, job and operations views |
| Backend tests | [tests](../tests/) | PostgreSQL-backed API, database, idempotency, provider, auth/webhook tests |
| Frontend tests | [web/src](../web/src/) | API client and shell component tests |
| Container/CI/host config | [Dockerfile](../Dockerfile), [docker-compose.yml](../docker-compose.yml), [ci.yml](../.github/workflows/ci.yml), [render.yaml](../render.yaml) | Prepared configuration; not built/deployed |

## Repository map

| Path | Responsibility and dependencies | If removed |
|---|---|---|
| `app/api`, `app/core`, `app/db`, `app/schemas`, `app/services`, `app/repositories` | HTTP boundary, shared security/config, SQLAlchemy models, validation contracts, use cases and persistence. The API composes these layers. | The backend loses its API, domain orchestration, persistence or security boundaries. |
| `app/providers/`, `app/worker.py` | Provider contract/mock adapter and the process that claims durable jobs; `app/repositories/jobs.py` persists leases, attempts and outcomes. | Queued work cannot be delivered/reconciled; provider code loses its replaceable adapter boundary. |
| `app/workers/` | Reserved directory currently tracked only by `.gitkeep`; no runtime worker implementation lives here. | Removing it has no runtime effect; the actual entry point is `app/worker.py`. |
| `mock_provider/` | Independent local HTTP simulator with its own state and deterministic success/failure scenarios; used by provider integration tests and demos. | No safe local provider integration target or repeatable simulated failures. |
| `web/` | React/TypeScript public product site and API-key-gated operator workspace. It calls FastAPI through `web/src/api.ts`. | No browser product experience; backend APIs remain independently callable. |
| `alembic/` and `alembic.ini` | Ordered PostgreSQL schema revisions invoked by the migration runner and CI. | Fresh databases cannot be created or upgraded through the repository's migration path. |
| `tests/` and `web/src/` test files | Backend integration/regression tests and frontend component/client tests. Backend fixtures target isolated `invoiceguard_test`. | The automated regression evidence disappears. |
| `scripts/` and `examples/` | Local DB/migration helpers, synthetic concurrency/provider demonstrations, bounded benchmarks, and sample invoice input. | Reproducible local labs and operational helpers are lost; production runtime does not import them as core request code. |
| `docs/`, `learning/`, `interview/` | Engineering evidence and limitations; concept notes; interactive interview preparation. Documentation is not runtime proof or learner mastery. | Operational context, traceable audit evidence and the staged learning materials become harder to find. |
| `.github/workflows/` | GitHub Actions checks migrations, backend and frontend quality. | Pushes no longer run the configured repository CI checks. |
| `pyproject.toml`, `web/package.json` and lockfiles, `.env.example` | Python/frontend dependencies and commands, reproducible JS dependency resolution, and placeholder-only local configuration. | Environment setup and dependency resolution become unreliable; `.env.example` is safe scaffolding, not a secret store. |
| `.local/` and `.env` | Ignored local PostgreSQL state and developer secrets. They are machine-local state, not source artifacts. | Removing them deletes local DB state/config and can require reinitialization; never commit their contents. |

The active worker loop is `app/worker.py`; `app/workers/` is only a tracked placeholder. The separate `mock_provider/` process is not the invoice worker. Keep those three facts distinct when explaining the design.

## Patterns visible in source

- **Repository pattern:** `InvoiceRepository` and its SQLAlchemy implementation hide persistence behind a protocol.
- **Adapter / dependency inversion:** `EInvoiceProvider` defines the contract; `MockMarminProvider` supplies the current implementation.
- **Strategy-like outcome classification:** provider result/error categories choose complete, retry, reconcile or manual-review behavior. Do not call this a framework-level Strategy hierarchy; the policies live in the worker.
- **State machine:** database status checks and guarded transitions govern invoice, job and webhook states.
- **Dependency injection:** FastAPI dependencies resolve scoped principals and app repositories; `create_app` composes dependencies.
- **Composition:** the API app combines middleware, routes, repositories, provider adapter and lifespan resources.

The code has abstractions and boundaries, but it is not necessary to label every class with a named design pattern. Read [PROJECT_CAPABILITY_MATRIX.md](../docs/PROJECT_CAPABILITY_MATRIX.md) for verified claims and limits.
