# Lesson 3 — Codebase navigation and ownership

This is study material for after the business lessons; it does not mark the learner as having studied or understood it. The repository map and interview fast paths follow the lesson.

## 1. Ye concept kya hai?

**Hinglish:** Codebase navigation ka matlab unfamiliar repository mein jaldi sahi file, function, test, configuration aur evidence dhoondhna. Sirf folder names yaad rakhna nahi; request ya behavior ko caller se implementation aur test tak follow karna.

## 2. Ye kyun zaroori hai?

Interview ya incident mein poora repo line-by-line padhna practical nahi. Ek reliable search path se sawal ka jawab, bug ka owner aur relevant test jaldi identify hota hai. Guess karne ke bajay source dekhne se outdated docs ya folder naming ke traps kam hote hain.

## 3. Real-world problem kya solve karta hai?

Misaal: invoice create hone ke baad duplicate job ban rahi ho. Sirf React form dekhne se bug nahi milega. Route, service, idempotency repository, database constraint aur concurrency test trace karna padega. Har layer ka role dhoondhne se fix sahi boundary par hota hai.

## 4. Simple analogy

**Hinglish:** Badi building mein ek hi master plan aur signboards hote hain. Agar paani leak ho, pehle floor/zone identify karte hain, phir pipe ka map, valve aur maintenance record dekhte hain. Repo guide bhi aise hi source, dependency aur test tak pahunchata hai.

## 5. Internally kaise kaam karein?

1. Behavior ko ek concrete sawal banao: “same key replay par job kahan prevent hoti hai?”
2. `rg` se symbol/test search karo; `rg --files` se path inventory lo.
3. Caller se callee trace karo, phir data model/query/exception path inspect karo.
4. Named test se behavior assertion verify karo; test pass ko deployment proof mat samjho.
5. Git history/diff se pata karo behavior kis change ne introduce kiya; docs ko source ke against verify karo.

## 6. InvoiceGuard mein kahan use hota hai?

Create behavior ke liye `app/api/v1.py::create_invoice` → `app/services/invoices.py::InvoiceService.create_idempotent` → `app/services/idempotency.py::invoice_request_fingerprint` → `app/repositories/invoices.py::SqlAlchemyInvoiceRepository.create_idempotent` trace karo. Relevant evidence `tests/test_idempotency.py` aur `tests/test_provider_integration.py` mein hai. Worker behavior alag process hai: `app/worker.py::InvoiceWorker.run_once`; `app/workers/` sirf placeholder directory hai. Mock provider `mock_provider/` mein apni process aur SQLite state rakhta hai.

## 7. Kaunse paths/functions important hain?

| Sawal | Source → function | Role |
|---|---|---|
| HTTP contract/auth/error? | `app/api/v1.py::create_invoice`, `app/core/auth.py::require_api_key`, `app/main.py::create_app` | route, scope dependencies, app wiring/error mapping |
| Validation/fingerprint? | `app/schemas/invoice.py::InvoiceCreate`, `app/services/idempotency.py::invoice_request_fingerprint` | typed validation and deterministic request identity |
| Atomic persistence? | `app/repositories/invoices.py::SqlAlchemyInvoiceRepository.create_idempotent` | transaction and conflict/replay path |
| Job/recovery? | `app/repositories/jobs.py::claim_next`, `app/worker.py::InvoiceWorker.run_once` | lease, claim, external work and outcome scheduling |
| Provider/webhook? | `app/providers/contracts.py::EInvoiceProvider`, `app/repositories/webhooks.py::receive` | adapter boundary and durable callback inbox |
| Browser/API? | `web/src/pages/WorkspacePages.tsx::InvoiceCreatePage`, `web/src/api.ts::api.create` | user form and typed HTTP boundary |
| Schema/test/deploy? | `app/db/models.py`, `alembic/versions/`, `tests/`, `.github/workflows/ci.yml` | relational constraints, schema history, regression, automated checks |

Parameters and return values matter: e.g. `create_idempotent` takes validated payload, key/fingerprint and tenant context, then returns an invoice record plus replay flag; `claim_next` takes worker/time/lease inputs and returns `JobLease | None`. See the [complete lifecycle trace](04-complete-request-flow.md) for each call’s errors, queries and next step.

## 8. Iske bina kya hoga?

**Hinglish:** Developer wrong layer edit kar sakta hai, tests se unrelated behavior miss kar sakta hai, ya `app/workers/` ko actual worker samajh sakta hai. Architecture explanation vague rahegi aur docs mein purana claim current capability jaisa repeat ho sakta hai.

## 9. Alternatives kya hain?

- IDE “go to definition” and call hierarchy.
- Language server/index search.
- `rg` plus explicit test/source links.
- Architecture diagrams and generated API docs.
- Read every file in alphabetical order.

Tools complement karte hain: IDE convenient hai, but checked-out source and test assertions authority rehte hain. Alphabetical full read slow hai aur behavior/call relationships ko surface nahi karta.

## 10. Is repo ka approach kyun?

Fast-path tables problem ke hisaab se file batati hain; repository map dependencies/ownership samjhata hai; lifecycle trace actual call chain deta hai; capability matrix test/deployment boundary batati hai. `rg` quick source lookup deta hai. Ye combination repo ke actual layered layout ko match karta hai; kisi team ke liye ek hi navigation style best nahi hoti.

## 11. Limitations kya hain?

- Paths/functions badlenge to docs and line anchors stale ho sakte hain; revalidate karna hoga.
- Map har helper, SQL statement ya every frontend component ka inventory nahi.
- Test fixture behavior production deployment ka substitute nahi.
- Pattern names (Repository, Adapter) explanatory labels hain; har class ko framework pattern samajhna galat hoga.
- Current local/CI checks mock provider aur bounded tests tak hain; real provider/cloud behavior repo search se verify nahi hota.

## 12. Interviewer kya pooch sakta hai?

1. Duplicate invoice request debug karte waqt kaunse files pehle khologe, aur kyun?
2. `app/worker.py` aur `app/workers/` mein actual execution kahan hai?
3. Test assertion aur capability matrix mein claim conflict ho to kya verify karoge?
4. Kisi API behavior ka caller, query aur error mapping kaise trace karoge?

**Professional English answer:** “I start with the user-visible behavior or endpoint, follow its caller chain into the service and repository, inspect the database constraints and named tests, then compare deployment claims with workflow/runtime evidence. I use search and diagrams to navigate, but source and assertions decide what I claim.”

## Active recall — Lesson 3

Without opening every file, trace where InvoiceGuard prevents a same-key invoice replay from creating another job. Name the route, service, repository, and one test that verifies it. The tracker remains **Not studied** until you complete and explain this exercise.

---

## Interview fast paths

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
