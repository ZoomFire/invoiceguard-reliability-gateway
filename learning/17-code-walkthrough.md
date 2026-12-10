# Phase 3 code walkthrough

Historical notes below retain examples from earlier phases. For the current source map and end-to-end trace, use [Phase 10 codebase navigation](../interview/03-codebase-navigation.md) and [request flow](../interview/04-complete-request-flow.md). Confirm line numbers with `rg -n` after code changes.

Current anchors: app assembly and readiness/errors are in `app/main.py`; routes in `app/api/v1.py`; nested schemas in `app/schemas/invoice.py`; PostgreSQL mappings in `app/db/models.py`; transactions in `app/repositories/invoices.py`; engine/session setup in `app/db/session.py`; Alembic revisions in `alembic/versions/`; database tests in `tests/test_database.py`.

| Responsibility | Source anchor |
|---|---|
| App assembly and error envelopes | `app/main.py:27`, `app/main.py:54`, `app/main.py:65`, `app/main.py:68` |
| Route dependency and invoice handlers | `app/api/v1.py:17`, `app/api/v1.py:26`, `app/api/v1.py:37`, `app/api/v1.py:67`, `app/api/v1.py:76` |
| Invoice fields and total validation | `app/schemas/invoice.py:39`, `app/schemas/invoice.py:66` |
| Repository contract and SQLAlchemy implementation | `app/repositories/invoices.py:42`, `app/repositories/invoices.py:51`, `app/repositories/invoices.py:59`, `app/repositories/invoices.py:124`, `app/repositories/invoices.py:201`, `app/repositories/invoices.py:223` |
| Use-case layer and fingerprint call | `app/services/invoices.py:8`, `app/services/invoices.py:12` |
| Canonical JSON and SHA-256 | `app/services/idempotency.py:15`, `app/services/idempotency.py:42` |
| SQLAlchemy engine/session lifecycle | `app/db/session.py:9`, `app/db/session.py:21` |
| Typed relational/idempotency mappings | `app/db/models.py:28`, `app/db/models.py:47`, `app/db/models.py:89`, `app/db/models.py:115` |
| Idempotency/concurrency tests | `tests/test_idempotency.py:42`, `tests/test_idempotency.py:80`, `tests/test_idempotency.py:158`, `tests/test_idempotency.py:241` |
| Phase 3 Alembic migration | `alembic/versions/20261209_03_idempotency_records.py:8` |
| Correlation middleware | `app/core/middleware.py:14` |
| API tests and client fixture | `tests/test_api.py:10`, `tests/test_api.py:34` |

## Request journey
1. `app/main.py` creates the FastAPI application, repository instance, middleware, routes, and error handlers.
2. `app/core/middleware.py` picks a valid incoming UUID request ID or generates one, then puts it on the response and access log.
3. `app/api/v1.py` validates the required header, binds HTTP method/path, and obtains InvoiceService via `Depends`.
4. `app/schemas/invoice.py` validates nested request objects, decimal strings, and the computed total.
5. `app/services/idempotency.py` canonicalizes semantic request data and hashes it with SHA-256; item order is preserved.
6. `app/services/invoices.py` delegates the key and fingerprint to the repository.
7. `app/repositories/invoices.py` atomically claims `(tenant, operation, key)`, creates invoice/items or reloads the original, and rejects fingerprint/business conflicts.
8. The route returns the invoice response and sets `Idempotency-Replayed`; it logs request ID/replay state without the key or payload.
7. `InvoiceRead` serializes the dataclass to the response JSON.

## Phase 2 database request path (foundation)

1. `create_app()` reads `DATABASE_URL`, creates an SQLAlchemy engine/session factory, and injects `SqlAlchemyInvoiceRepository`.
2. Route validates `InvoiceCreate` and calls `InvoiceService`.
3. The repository creates header/item ORM objects and enters `session_factory.begin()`.
4. `flush()` sends INSERTs while the transaction remains open and lets PostgreSQL apply constraints/return timestamps.
5. `_to_record()` maps persisted objects to the public response model.
6. Exiting the context commits; an exception (such as CHECK violation) rolls the whole unit back.

## Key design boundaries
- `InvoiceRepository` is a Python Protocol: structural contract for `create`, `get`, and `list`.
- `SqlAlchemyInvoiceRepository` writes durable PostgreSQL rows; there is no in-memory fallback.
- `app/db/session.py` owns the pooled Engine and Session factory; each repository operation gets a short-lived Session.
- `app/db/models.py` maps typed Python attributes to PostgreSQL UUID, NUMERIC, date, JSON and timestamp columns with named constraints.
- Alembic owns schema changes. App startup does not call `create_all()`.
- `InvoiceService` is the use case layer. Routes translate HTTP into service calls; repository translates calls into storage operations.
- `create_app(repository=...)` allows tests to create isolated app state.

## Phase 3 idempotency transaction path

1. FastAPI requires a 1–128 character ASCII `Idempotency-Key` and validates the invoice body before the handler runs.
2. Service fingerprints normalized invoice semantics. JSON object keys are sorted, money is rendered to 2 decimals, quantities to 3, dates use ISO form, and line-item ordering stays significant.
3. Repository begins `SessionFactory.begin()` and executes PostgreSQL `INSERT ... ON CONFLICT DO NOTHING RETURNING id` against `uq_idempotency_tenant_operation_key`.
4. If the insert claims the key, the repository adds the invoice and items, flushes, then marks the record completed with invoice ID and status 201. Context exit commits all state.
5. If the key already exists, a matching fingerprint loads the tenant-scoped invoice and returns it as a replay. A different fingerprint raises `IdempotencyKeyReuseError` and maps to HTTP 409.
6. A different key with the same tenant/reference hits the separate invoice unique constraint. `Session.begin()` rolls back the unsuccessful key claim before the named constraint is mapped to 409.

The claim is uncommitted while work is in progress. A crash before commit rolls everything back; a crash after commit but before the HTTP response is recovered by replay. No raw key or invoice payload is logged. See `docs/RELIABILITY.md` for sequence diagrams, and `docs/SECURITY.md` for the fixed demo-tenant/authentication boundary.

## Financial rule
For every line: multiply Decimal quantity by Decimal unit price, round that extension to cents using `ROUND_HALF_UP`, then add the supplied Decimal tax amount. Sum lines and compare against submitted total. It is a documented demo rule, not a tax calculation system.

## Errors and request tracing
Validation errors return 422 with field locations. Missing invoices return 404. Duplicate reference returns 409. All error bodies include code, message, details, and request ID. Middleware logs method/path/status/duration with the same request ID. Unexpected exception text is not returned to the caller.

Database connectivity is checked by `/ready`, not `/health`. `/health` remains 200 while PostgreSQL is down; `/ready` returns 503. Database operation failures return standardized 503 errors.

## Phase 5 job execution journey

1. `app/api/v1.py:create_invoice` passes request correlation ID, local mock scenario, and configured max attempts to `InvoiceService`.
2. `app/services/invoices.py:create_idempotent` computes the canonical request fingerprint and calls the repository.
3. `app/repositories/invoices.py:create_idempotent` uses one `SessionFactory.begin()` for idempotency claim, invoice/items, provider submission, pending job, and initial audit event. An existing completed key replays before creating any new work.
4. `app/worker.py:InvoiceWorker.run_once` calls `SqlAlchemyJobRepository.claim_next`; claim commits ownership, deadline and fencing token before leaving the repository.
5. The worker commits `mark_external_started`, then calls the provider adapter outside a DB transaction. Result classification chooses terminal completion, safe scheduled retry, reconciliation, or manual review.
6. `app/repositories/jobs.py` validates worker ID, claim UUID, fencing token and unexpired lease before any state mutation. A stale owner raises `StaleJobLeaseError`.
7. Retry scheduling persists `scheduled_at`, never sleeps while holding a DB transaction. `Retry-After` is a lower bound; exponential backoff/jitter spreads later attempts.
8. Ambiguous response changes job type to `reconcile_submission`. The adapter looks up stable external reference. The local mock's strong not-found contract permits safe resubmission; a real provider needs verified contract evidence.
9. Each transition appends an audit event. `GET /api/v1/invoices/{id}/events`, `/api/v1/jobs`, `/api/v1/metrics`, and `/api/v1/workers/health` expose persisted state.

**Hinglish:** pehle transaction me invoice aur job dono pakke; phir worker chhota claim leta; database transaction band karke provider call karta; jawab safe ho to complete, doubt ho to pehle lookup. Purana worker token se reject hota hai. Actual successful local event order: `invoice.queued → job.claimed → job.external_started → invoice.accepted`.
# Phase 6 end-to-end walkthrough

## ERP request

`X-API-Key` → `app/core/auth.py:require_api_key` parses prefix, hashes full credential, constant-time compares, checks active/expiry/tenant and constructs `Principal`. `require_scope` checks permission. `app/api/v1.py` passes the principal tenant to service/repository. `InvoiceRepository.create_idempotent` binds idempotency claim, invoice/items, provider submission, processing job and audit in one transaction. Client-supplied tenant is never read.

## Provider event

Mock provider `/v1/webhooks/deliver` stores a synthetic event in its separate SQLite DB, signs timestamp + event ID + raw JSON and sends a real HTTP POST with up to three attempts. InvoiceGuard body-size middleware caps bytes; receiver checks timestamp and HMAC before JSON parsing; account mapping supplies tenant. The unique inbox row is committed before response.

The existing worker first claims normal invoice jobs. When none are eligible, `SqlAlchemyWebhookRepository.process_one()` claims one inbox row with `FOR UPDATE SKIP LOCKED`, locks the matching tenant invoice, checks revision/terminal safety and atomically updates provider submission, invoice, audit and inbox state.

Hinglish: pehle machine ID + scope check; phir tenant key ke record se. Callback mein raw bytes ka HMAC verify; pehle DB inbox commit; fir worker state update. Duplicate callback does not create second event.

## Phase 7 frontend path

`web/src/main.tsx` maps public routes and `/app` workspace routes. `components/Shell.tsx` keeps site navigation separate from operations navigation. `session.tsx` holds theme and the user-pasted key in memory. `api.ts` sends `X-API-Key` and idempotency headers through the same-origin `/api/v1` path. `WorkspacePages.tsx` uses TanStack Query for server reads, and the invoice form uses integer decimal units for its estimate before FastAPI validates the submitted total. `PlaygroundPage.tsx` calls actual local mock scenarios with synthetic data. The FastAPI static mount serves a built SPA only when `web/dist/index.html` exists.

Verification status: TypeScript and ESLint pass. Vite is blocked by Windows Application Control, so source inspection is not equivalent to a rendered browser walkthrough.

## Phase 8 QA and benchmark path

`tests/conftest.py` parses the dedicated test DSN, truncates only `invoiceguard_test`, and disposes pools. `tests/test_config_security.py` proves unsupported production mode raises validation errors. `scripts/benchmark_api.py` replaces runtime DB settings with guarded test URLs, starts the actual FastAPI app on an ephemeral loopback socket, issues temporary test keys, measures health/list/same-key POST latency, verifies PostgreSQL invoice/job/idempotency counts, and removes only run-prefixed test data in FK-safe order. It never starts the worker or contacts the external world.

`web/vitest.config.ts` runs `api.test.ts` in jsdom; it checks auth headers/error mapping/no retry and integer-cent synthetic totals. `components/Shell.test.tsx` drives menu route selection, Escape, theme naming and the no-key workspace gate through user-visible roles. Real local browser inspection additionally loaded 20 route patterns across eight widths. That browser sweep is manual tooling evidence, not Playwright automation.

Current full run: backend 66 passed; frontend 7 passed; backend statement coverage 80%. The test report lists unexecuted chaos, browser and deployment checks separately.

## Phase 9 deployment path

`Dockerfile` uses Node builder → Python dependency builder → runtime image, then copies `web/dist`, Alembic and app/provider code. `scripts/container_entrypoint.sh` builds private provider/webhook URLs from hostports, optionally owns the provider data mount, and launches the app as UID `invoiceguard` through `gosu`. `docker-compose.yml` wires PostgreSQL → locked migration → API/worker and private mock provider; named volumes persist local state. `.github/workflows/ci.yml` separates PostgreSQL backend integration from frontend checks. `render.yaml` defines the paid web/worker/private-provider/Postgres topology. Docker/cloud configuration is not executed. The public GitHub CI first run passed frontend and exposed a hard-coded local port in two outage tests; tests now allocate an unused port and pass locally, with remote rerun pending.
