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

## Patterns visible in source

- **Repository pattern:** `InvoiceRepository` and its SQLAlchemy implementation hide persistence behind a protocol.
- **Adapter / dependency inversion:** `EInvoiceProvider` defines the contract; `MockMarminProvider` supplies the current implementation.
- **Strategy-like outcome classification:** provider result/error categories choose complete, retry, reconcile or manual-review behavior. Do not call this a framework-level Strategy hierarchy; the policies live in the worker.
- **State machine:** database status checks and guarded transitions govern invoice, job and webhook states.
- **Dependency injection:** FastAPI dependencies resolve scoped principals and app repositories; `create_app` composes dependencies.
- **Composition:** the API app combines middleware, routes, repositories, provider adapter and lifespan resources.

The code has abstractions and boundaries, but it is not necessary to label every class with a named design pattern. Read [PROJECT_CAPABILITY_MATRIX.md](../docs/PROJECT_CAPABILITY_MATRIX.md) for verified claims and limits.
