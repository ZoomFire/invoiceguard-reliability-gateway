# InvoiceGuard architecture atlas (Phase 10)

This is a source-backed map of the current repository. It distinguishes implemented local behavior from infrastructure that is only prepared. See the [capability matrix](PROJECT_CAPABILITY_MATRIX.md) for verification status and caveats.

## Runtime request and worker paths

```mermaid
flowchart LR
  ERP[ERP client] -->|API key + JSON| MW[FastAPI middleware / request ID]
  MW --> RT[Versioned API route]
  RT --> AU[API key auth + scope]
  AU --> SV[Invoice service / canonical fingerprint]
  SV --> RP[Invoice repository]
  RP -->|single transaction| PG[(PostgreSQL)]
  PG -->|201 queued response| ERP
  PG --> JOB[Durable processing job]
  JOB --> CL[Worker claim: SKIP LOCKED + lease + fencing]
  CL -->|commit claim before network| AD[Provider adapter]
  AD -->|HTTP| MP[Mock provider process]
  MP --> SQ[(Separate SQLite state)]
  AD --> OUT[Classify outcome / retry / reconcile]
  OUT -->|transactional state + audit| PG
  MP -->|signed callback| WH[Webhook receiver]
  WH -->|verified, deduped inbox| PG
  PG --> IN[Worker processes webhook inbox]
  IN -->|state + audit| PG
```

Creation starts at `app/api/v1.py::create_invoice`, is authenticated by `app/core/auth.py`, normalized/fingerprinted by `app/services/invoices.py` and `app/services/idempotency.py`, then persisted through `app/repositories/invoices.py`. The repository transaction includes idempotency claim/result, invoice/items, provider submission, processing job, and audit event. PostgreSQL constraints arbitrate duplicates across API processes.

`app/worker.py::InvoiceWorker.run_once` claims durable work via `app/repositories/jobs.py`, commits before provider HTTP, and persists bounded retry or reconciliation state. `app/repositories/webhooks.py` separately authenticates event receipt and applies normalized inbox updates with invoice locking and audit in a DB transaction. The mock provider (`mock_provider/main.py`) owns separate SQLite persistence; this boundary is not an atomic distributed transaction.

## Current relational model

```mermaid
erDiagram
  TENANTS ||--o{ API_KEYS : authenticates
  TENANTS ||--o{ WEBHOOK_INTEGRATIONS : maps_provider_account
  TENANTS ||--o{ WEBHOOK_EVENTS : scopes
  TENANTS ||--o{ INVOICES : owns
  INVOICES ||--|{ INVOICE_ITEMS : contains
  INVOICES ||--o{ IDEMPOTENCY_RECORDS : response_reference
  INVOICES ||--o{ PROVIDER_SUBMISSIONS : submits
  INVOICES ||--o{ PROCESSING_JOBS : processes
  PROVIDER_SUBMISSIONS ||--o{ PROCESSING_JOBS : schedules
  INVOICES ||--o{ AUDIT_EVENTS : records
  PROCESSING_JOBS o|--o{ AUDIT_EVENTS : generates
  PROCESSING_JOBS o|--o{ WORKER_HEARTBEATS : active_job

  TENANTS { uuid id PK }
  API_KEYS { uuid id PK; uuid tenant_id FK; varchar key_prefix UK; varchar key_digest; jsonb scopes }
  WEBHOOK_INTEGRATIONS { uuid id PK; uuid tenant_id FK; varchar provider; varchar provider_account_id }
  WEBHOOK_EVENTS { uuid id PK; uuid tenant_id FK; varchar provider_event_id; varchar external_reference; varchar status; varchar payload_digest }
  INVOICES { uuid id PK; uuid tenant_id FK; varchar reference_number; numeric subtotal; numeric tax_amount; numeric total_amount; varchar processing_status }
  INVOICE_ITEMS { uuid id PK; uuid invoice_id FK; numeric quantity; numeric unit_price; numeric tax_amount; numeric line_total }
  IDEMPOTENCY_RECORDS { uuid id PK; uuid tenant_id FK; uuid invoice_id FK; varchar operation; varchar idempotency_key; varchar request_fingerprint }
  PROVIDER_SUBMISSIONS { uuid id PK; uuid invoice_id FK; varchar provider; varchar external_reference; varchar status }
  PROCESSING_JOBS { uuid id PK; uuid tenant_id FK; uuid invoice_id FK; uuid provider_submission_id FK; varchar status; bigint fencing_token }
  AUDIT_EVENTS { uuid id PK; uuid tenant_id FK; uuid invoice_id FK; uuid job_id FK; varchar event_type; varchar correlation_id }
  WORKER_HEARTBEATS { varchar worker_id PK; uuid active_job_id FK; varchar status }
```

The diagram summarizes foreign-key links, not all unique/check/index constraints. `webhook_events` deliberately has no invoice FK: an event can arrive before its reference resolves. Tenant filters in repository/API queries enforce authorization; foreign keys do not provide row-level tenant isolation. PostgreSQL RLS is not enabled. The authoritative column definitions are in `app/db/models.py` and migrations.

## Invoice and job lifecycles

```mermaid
stateDiagram-v2
  [*] --> queued: invoice + job commit
  queued --> processing: worker claims job
  processing --> accepted: provider confirms
  processing --> rejected: provider rejects
  processing --> retry_scheduled: known-safe retry
  processing --> submission_uncertain: timeout / malformed response
  processing --> provider_pending: provider says pending
  submission_uncertain --> reconciling: status lookup job
  reconciling --> accepted: lookup confirms
  reconciling --> rejected: lookup rejects
  reconciling --> retry_scheduled: definitive not found
  reconciling --> manual_review: ambiguity exhausted
  retry_scheduled --> processing: due submission job claimed
  retry_scheduled --> failed: safe attempts exhausted
  failed --> queued: development/test recovery endpoint
```

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> processing: SKIP LOCKED claim; lease + fencing token
  retry_scheduled --> processing: due claim
  processing --> completed: terminal result saved
  processing --> retry_scheduled: safe retry or next reconciliation
  processing --> dead_lettered: safe attempts exhausted
  processing --> manual_review: ambiguous outcome exhausted
  processing --> pending: expired lease; pre-external stage is safe
  processing --> retry_scheduled: expired lease after external start; reconcile first
```

Invoice state and job state are separate projections. The worker persists the external-start stage before provider I/O so expired-lease recovery can distinguish a call that was not started from one whose remote outcome may be unknown. See [processing state machine](STATE_MACHINE.md), [queue architecture](QUEUE_ARCHITECTURE.md), and [`SqlAlchemyJobRepository.claim_next`](../app/repositories/jobs.py).

## Authentication and authorization flow

```mermaid
sequenceDiagram
  participant C as ERP client
  participant F as FastAPI dependency
  participant DB as PostgreSQL
  participant R as Route/repository
  C->>F: X-API-Key
  F->>F: Parse key prefix; reject malformed input
  F->>DB: Find key by public prefix
  DB-->>F: Digest, scopes, tenant, expiry/status
  F->>F: SHA-256 + constant-time digest compare
  F->>F: Check active tenant/key, expiry, process-local quota
  F->>R: Principal(tenant_id, scopes)
  R->>R: Enforce required scope and tenant filter
  R-->>C: Resource or 401/403/404
```

The credential is issued one time and only its SHA-256 digest is stored. The public prefix locates a candidate row; digest comparison validates the secret. Scope checks are separate from authentication, and data repositories still filter by the principal tenant. In-process rate limits are neither durable nor shared between instances. Sources: `app/core/auth.py::issue_api_key`, `require_api_key`, `require_scope`; route dependencies and repository predicates in `app/api/v1.py` and `app/repositories/`.

## Provider and webhook flows

Provider HTTP is executed by the worker after the claim transaction commits. A definitive provider acceptance/rejection is persisted; a known-safe retry is scheduled with bounded exponential backoff/jitter and honors `Retry-After`; timeout or malformed response schedules reconciliation by stable external reference before resubmission. See [retry policy](RETRY_POLICY.md) and [reconciliation](RECONCILIATION.md). This is validated against the local mock contract only.

```mermaid
sequenceDiagram
  participant C as ERP client
  participant A as FastAPI
  participant P as PostgreSQL
  participant W as Invoice worker
  participant G as Mock provider
  C->>A: POST invoice + idempotency key
  A->>P: Atomic claim + invoice/items + submission + job + audit
  P-->>A: Commit
  A-->>C: 201 queued
  W->>P: Claim due job (SKIP LOCKED, lease, fencing)
  P-->>W: Commit claim
  W->>P: Persist external_started boundary
  W->>G: Submit stable external reference
  alt definitive accepted or rejected
    G-->>W: terminal result
    W->>P: Complete job/submission/invoice + audit
  else timeout or malformed response
    G-->>W: ambiguous outcome
    W->>P: Schedule reconcile job; mark uncertain
    W->>G: Later lookup by stable external reference
    alt confirmed terminal state
      G-->>W: accepted / rejected
      W->>P: Persist terminal state + audit
    else definitive not found under mock contract
      G-->>W: not_found
      W->>P: Schedule safe resubmission
    else inconclusive
      G-->>W: pending / inconclusive
      W->>P: Reconcile again or manual review
    end
  end
```

Webhook receipt verifies the mock protocol's timestamp, event ID, raw-body HMAC, payload and trusted provider-account mapping, then inserts a digest-backed inbox event with a unique provider/account/event key before returning an acknowledgement. The worker later locks and processes the event and invoice together with audit changes. Duplicate delivery is acknowledged without applying a second transition. This is not the real Marmin webhook signature/payload contract. See [webhook protocol](WEBHOOK_PROTOCOL.md) and [webhook architecture](WEBHOOK_ARCHITECTURE.md).

## CI workflow architecture

```mermaid
flowchart TB
  PUSH[Push to main / PR / manual run] --> GH[GitHub Actions]
  GH --> BE[Backend job: Ubuntu + PostgreSQL 16 service]
  BE --> PY[Python 3.12 / install / Ruff / Pyright / pip check]
  PY --> MIG[Fresh Alembic migration]
  MIG --> PT[PostgreSQL pytest + coverage]
  GH --> FE[Frontend job: Ubuntu + Node 22]
  FE --> NPM[npm ci]
  NPM --> TS[Typecheck / ESLint / Vitest / Vite build]
```

The jobs are independent; this workflow does not build/publish Docker images or deploy. The first observed run passed frontend but exposed two outage tests that assumed local-only PostgreSQL port `55432`; GitHub uses service port `5432`, so the tests accidentally connected to a healthy database. The tests now select an unused loopback port. Green run [48499355306](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48499355306) on commit `28cdeb9` verifies both jobs, 66 backend tests, migration, quality checks and frontend build.

## Frontend and API boundary

```mermaid
flowchart LR
  B[Browser] -->|same-origin JSON| API[FastAPI API]
  B --> APP[React Router layouts]
  APP --> PUBLIC[Public product pages]
  APP --> GATE[In-memory API-key gate]
  GATE --> WORK[Workspace pages]
  WORK --> CLIENT[Typed client: web/src/api.ts]
  CLIENT --> API
  API --> AUTH[Server-side key, scope, tenant checks]
  API --> PG[(PostgreSQL-backed resources)]
```

Frontend source is under `web/src`: route composition in `main.tsx`, API calls in `api.ts`, key/session state in `session.tsx`, and public/workspace routes under `pages/`. The browser holds the API key in memory; a reload clears it. Frontend gating improves product flow but is not an authorization boundary. Backend authentication and tenant checks remain authoritative. The playground uses deterministic mock scenarios and is not a live payment/provider console.

## Deployment topology and verification boundary

The target topology is documented in [deployment architecture](DEPLOYMENT_ARCHITECTURE.md): one image for API, worker, and private mock process; managed PostgreSQL; separate persistent mock-provider SQLite disk. Dockerfile, Compose, GitHub Actions workflow, and Render Blueprint exist in source. Docker has not been built locally and no cloud resources have been provisioned. The public GitHub repository is [`ZoomFire/invoiceguard-reliability-gateway`](https://github.com/ZoomFire/invoiceguard-reliability-gateway). The latest observed main-branch CI run, [48500124285](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48500124285), passed on `f47fd54`; treat deployment topology as prepared infrastructure-as-code, not a deployed service.

## Component ownership

| Concern | Primary source | Responsibility |
|---|---|---|
| App creation, lifecycle, middleware, static assets | `app/main.py` | Construct app and shared resources, mount routes/static build, close resources |
| HTTP endpoints and status mapping | `app/api/v1.py` | Validate protocol-level inputs, call service/repository, serialize responses |
| Credentials and scopes | `app/core/auth.py` | Validate hashed API key and enforce route scopes |
| Request normalization | `app/services/idempotency.py` | Canonical JSON and stable request fingerprint |
| Invoice use case | `app/services/invoices.py` | Coordinate validation, identity, and persistence behavior |
| Atomic invoice writes | `app/repositories/invoices.py` | Persist claim, invoice/items, submission, job, and audit transactionally |
| Durable queue claims | `app/repositories/jobs.py` | Claim due work, lease/fence ownership, recover expired leases |
| Provider contract/adapter | `app/providers/contracts.py`, `app/providers/mock_marmin.py` | Normalize provider boundary and implement mock HTTP contract |
| Worker orchestration | `app/worker.py` | Execute jobs, classify responses, schedule retries/reconciliation |
| Webhook inbox | `app/repositories/webhooks.py` | Persist/dedupe events and apply guarded state transitions |
| UI/session/API client | `web/src/` | Product pages and typed same-origin API interactions |
| Schema evolution | `alembic/versions/` | Versioned DDL; app startup does not create production tables |

