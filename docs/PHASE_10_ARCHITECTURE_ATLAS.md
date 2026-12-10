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

The jobs are independent; this workflow does not build/publish Docker images or deploy. The first observed run passed frontend but exposed two outage tests that assumed local-only PostgreSQL port `55432`; GitHub uses service port `5432`, so the tests accidentally connected to a healthy database. The tests now select an unused loopback port. Latest run [48501760675](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48501760675) on commit `27cdb8e` succeeded with both backend and frontend jobs (55 seconds total). The preceding detailed run [48500928270](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48500928270) recorded 66 backend tests, migration, quality checks and frontend build.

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

The target topology is documented in [deployment architecture](DEPLOYMENT_ARCHITECTURE.md): one image for API, worker, and private mock process; managed PostgreSQL; separate persistent mock-provider SQLite disk. Dockerfile, Compose, GitHub Actions workflow, and Render Blueprint exist in source. Docker has not been built locally and no cloud resources have been provisioned. The public GitHub repository is [`ZoomFire/invoiceguard-reliability-gateway`](https://github.com/ZoomFire/invoiceguard-reliability-gateway). The latest observed main-branch CI run, [48501760675](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48501760675), passed on `27cdb8e`; treat deployment topology as prepared infrastructure-as-code, not a deployed service.

## Component contracts and operational behavior

Each component below documents its contract, dependencies, failure boundary, recovery behavior, and security/performance constraints. These are observed repository behaviors, not production SLO guarantees.

### App composition and HTTP boundary

- **Source/functions:** `app/main.py::create_app`, lifespan, `/health`, `/ready`; `app/api/v1.py` route functions; request-context and request-size middleware.
- **Input → output:** environment-backed settings plus HTTP request → JSON/status response, request/correlation ID, or static frontend response.
- **Dependencies and responsibility:** composes repositories, SQLAlchemy engine/session factory, provider HTTP client, routers and error handlers. Sync route functions perform DB work; FastAPI serves HTTP and OpenAPI.
- **Failure and recovery:** database-dependent handlers/readiness return 503; request validation is 422; conflict/not-found/provider errors are normalized. Client may retry a create using the same idempotency key. Lifespan closes engine/client resources.
- **Security and performance:** request IDs and body-size limits are middleware concerns; docs/security middleware do not replace API auth. DB-bound sync routes use FastAPI's thread pool; readiness checks storage availability, while `/health` is process liveness only.

### Authentication, authorization, and tenant scope

- **Source/functions:** `app/core/auth.py::issue_api_key`, `require_api_key`, `require_scope`; tenant predicates in repositories.
- **Input → output:** `X-API-Key` → `Principal(key_id, tenant_id, scopes)` or 401/403/429.
- **Dependencies and responsibility:** PostgreSQL `api_keys` and `tenants`; prefix lookup, SHA-256 digest comparison, active/expiry checks, then scope authorization.
- **Failure and recovery:** missing, malformed, expired, revoked, suspended or unknown credentials return 401; missing scope returns 403; DB outage returns 503; quota exhaustion returns 429 with `Retry-After`. Operators must issue/rotate credentials outside the public UI.
- **Security and performance:** plaintext is returned only at issue time and is not persisted; digest compare is constant-time; tenant comes from the validated principal and all tenant-owned reads must filter by it. Rate limiting is process-local and auth performs DB lookup per request; there is no PostgreSQL RLS or distributed quota.

### Validation, idempotency, and invoice transaction

- **Source/functions:** `app/schemas/invoice.py`; `app/services/idempotency.py::invoice_request_fingerprint`; `app/services/invoices.py::InvoiceService.create_idempotent`; `app/repositories/invoices.py::create_idempotent`.
- **Input → output:** validated invoice body, required key and principal tenant → canonical SHA-256 fingerprint plus invoice response and replay flag.
- **Dependencies and responsibility:** Pydantic schemas, service layer and PostgreSQL repository. One transaction claims `(tenant, operation, key)`, writes invoice/items, provider submission, job and audit, then marks the claim complete.
- **Failure and recovery:** matching key/body replays the original invoice; changed body under same key yields 409; duplicate business reference yields 409; failed writes roll back the transaction. Client retry after an ambiguous HTTP response uses the same key and unchanged payload.
- **Security and performance:** tenant is server-derived, key fingerprint is comparison-only and not encryption, no request payload is logged. Contending unique-key inserts wait on PostgreSQL arbitration; short transaction scope and indexed unique keys bound the critical section. Amounts use `Decimal`/PostgreSQL `NUMERIC`, not binary float.

### PostgreSQL and schema evolution

- **Source/functions:** `app/db/models.py`, `app/db/session.py`, `alembic/env.py`, `alembic/versions/`.
- **Input → output:** parameterized SQL/ORM operations and versioned migrations → durable relational state, constraint enforcement and transaction outcomes.
- **Dependencies and responsibility:** PostgreSQL is source of truth for invoices and durable jobs; SQLAlchemy manages connections; Alembic owns DDL. Runtime and migration URLs use separate roles.
- **Failure and recovery:** connection/query failures are mapped to 503 where handled; `/ready` checks the repository; migrations are rerun under the advisory-lock runner in the prepared deployment topology. Local dev/test recovery is documented in scripts; production backup/restore has not been exercised.
- **Security and performance:** runtime role is DML-oriented and migration role owns schema changes; foreign keys, checks, unique constraints and tenant predicates defend data integrity. Bounded connection pooling, partial/due-job indexes and query plans support local workload; high-availability, backups and production sizing are not verified.

### Durable queue and worker

- **Source/functions:** `app/repositories/jobs.py::claim_next`, `mark_external_started`, `schedule`; `app/worker.py::InvoiceWorker.run_once`, `_schedule_safe_retry`, `_schedule_reconciliation`.
- **Input → output:** due job row → leased/fenced `JobLease` → persisted completed, retry, reconciliation, dead-letter or manual-review state.
- **Dependencies and responsibility:** PostgreSQL queue/audit state plus provider adapter and optional webhook inbox. Claim transaction uses `FOR UPDATE SKIP LOCKED`; claim commits before external HTTP.
- **Failure and recovery:** known-safe transient outcomes schedule bounded exponential delay/jitter and honor `Retry-After`; timeout/malformed outcomes reconcile first; expired lease recovery examines `execution_stage`; stale fencing tokens cannot write. Exhaustion becomes dead letter or manual review according to ambiguity.
- **Security and performance:** lease tokens prevent stale local writes, not remote side effects. No secrets/raw provider body are stored in job state. One worker executes one job synchronously; lease renewal, autoscaling and sustained multi-host load are absent.

### Provider contract and mock integration

- **Source/functions:** `app/providers/contracts.py::EInvoiceProvider`, `app/providers/mock_marmin.py::MockMarminProvider`, `mock_provider/main.py`.
- **Input → output:** normalized `InvoiceSubmission` or external reference → normalized `ProviderResult` or typed provider exception.
- **Dependencies and responsibility:** HTTPX client to separate mock-provider process; that process persists provider records in its own SQLite database. Adapter contains provider-specific HTTP, status normalization and Retry-After parsing.
- **Failure and recovery:** mock tests model accepted, rejected, validation, rate-limit, unavailable, timeout, malformed and duplicate outcomes. Timeout may mean accepted; worker performs stable-reference status lookup. The real Marmin contract and idempotency behavior are not verified.
- **Security and performance:** mock endpoint is loopback/private by configuration, not a public provider integration. Request bodies are bounded and error messages avoid response-body leakage. HTTP client is pooled with a configured timeout; mock SQLite is a single-writer local simulator, not a throughput stand-in.

### Webhook receiver and durable inbox

- **Source/functions:** `app/api/v1.py::receive_mock_webhook`; `app/core/webhook_signatures.py`; `app/repositories/webhooks.py::receive`, `process_one`.
- **Input → output:** timestamp, event ID, signature and raw body → 202 for new persisted event, 200 for matching duplicate, or rejection/error status.
- **Dependencies and responsibility:** configured HMAC secret, trusted provider/account-to-tenant mapping and PostgreSQL inbox. Receipt verifies before acknowledgement; worker applies event and invoice changes transactionally with audit.
- **Failure and recovery:** bad signature/account is rejected; same event ID with changed digest conflicts; DB outage returns 503 without acknowledgement; unresolved invoice references receive bounded retries then fail for investigation. Duplicate redelivery is acknowledged without reapplying state.
- **Security and performance:** raw bytes are HMAC-verified with constant-time comparison, size and timestamp windows are enforced, and raw secrets/body are not persisted. Unique provider/account/event key and eligible-event index support dedupe/polling. Quota is process-local; retention and real-provider signature protocol remain unresolved.

### React product site and workspace

- **Source/functions:** `web/src/main.tsx`, `session.tsx`, `api.ts`, `pages/`, components and styles.
- **Input → output:** browser navigation, form input and optional in-memory API key → public content, local playground behavior or typed same-origin API data.
- **Dependencies and responsibility:** React Router, typed API client, server-state/query layer and FastAPI. Public pages are explorable; workspace calls require a key and server permission.
- **Failure and recovery:** API errors are surfaced in workspace flows; reload clears in-memory key. Vitest covers API-client and selected shell interactions, but Playwright authenticated flows and complete accessibility validation are not present.
- **Security and performance:** frontend gate is UX only; backend scope/tenant checks are authoritative. Key is not written to local storage. Build output is measured, but no LCP/INP/CLS or deployed browser performance has been captured.

### CI and deployment configuration

- **Source:** `.github/workflows/ci.yml`, `Dockerfile`, `docker-compose.yml`, `render.yaml`, `scripts/migrate_with_lock.py`.
- **Input → output:** Git push/PR → parallel backend PostgreSQL quality/test job and frontend type/lint/test/build job → check statuses; manifests describe (but do not instantiate) deployment resources.
- **Dependencies and responsibility:** GitHub-hosted Ubuntu, PostgreSQL service, Python 3.12, Node 22 and GitHub Actions. CI does not build/publish the Docker image or deploy to Render.
- **Failure and recovery:** failed check blocks a green status; latest observed main run [48501760675](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48501760675) passed. Docker/Compose runtime, hosted migration/deploy, cloud health and rollback have not been executed.
- **Security and performance:** workflow grants read-only contents permission and uses synthetic CI credentials. Deployment config separates API/worker/mock processes and serializes migrations, but image hardening, hosted secrets, backups and actual resource performance remain unverified.

