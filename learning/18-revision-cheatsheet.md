# InvoiceGuard backend and database revision cheatsheet

- Client → DNS/network → Uvicorn ASGI server → FastAPI middleware/router → schema validation → service → repository → response serialization.
- FastAPI/Pydantic validates shape; service/model validation enforces business rules.
- `GET` is safe/idempotent; `POST` is generally neither; `PUT` is idempotent by HTTP semantics.
- `201` means created; `202` means accepted for later processing; `422` means parsed request failed validation; `409` means state conflict.
- `Decimal` plus explicit rounding is appropriate for demo money calculations; float is approximate binary arithmetic.
- Async helps I/O overlap only when awaited operations are non-blocking. Blocking calls stall the event loop.
- Repository interface hides storage implementation; PostgreSQL holds durable invoices/items.
- Request ID links client response and structured access log.
- Swagger UI: `/docs`; OpenAPI JSON: `/openapi.json`.
- Invoice + items are one SQLAlchemy transaction; flush is not commit. A failure rolls both rows back.
- Alembic revisions `20261209_01`, `_02`, `_03` own the database schema; app startup never calls `create_all()`.
- Database checks include unique `(tenant_id, reference_number)`, foreign keys with RESTRICT, and NUMERIC money.
- Default PostgreSQL isolation is Read Committed; repeatable read keeps a transaction snapshot.
- Runtime role can DML; separate owner role applies migrations. Dev and test databases have separate URLs.
- POST invoice requires a 1–128 character `Idempotency-Key`; same key + same canonical input replays the saved 201 response.
- Key scope: `(tenant_id, operation, key)`; request digest is SHA-256 over sorted canonical JSON, normalized decimals, and preserved item ordering.
- Claim + invoice + items + completed status share one transaction. PostgreSQL unique constraint/`ON CONFLICT` coordinates independent workers/instances.
- Same key + changed data => 409. Different key + same tenant/reference => separate business unique constraint => 409.
- No process lock, Redis lock, or automatic idempotency-key expiry. Tenant scope comes from API-key metadata and is applied in repository queries; PostgreSQL RLS is not enabled.
- Local idempotency does not guarantee exactly-once external provider side effects. The durable job/reconciliation flow reduces ambiguity but still depends on the real provider contract.
- API-key authentication and scoped tenant-aware API access exist; the React workspace is key-gated. Rate limiting is process-local, the provider is a mock, and the app does not implement jurisdictional tax compliance.

## Phase 5 distributed systems

- Atomic handoff: one DB transaction writes invoice + items + idempotency + submission + job + audit.
- API acknowledges local persistence; provider acceptance is a later worker outcome.
- PostgreSQL queue: claim due row with `FOR UPDATE SKIP LOCKED`; commit before HTTP.
- Lease bounds ownership. Fencing token prevents stale worker writes; it cannot undo remote calls.
- At-least-once execution is realistic; arbitrary exactly-once external effects are not guaranteed.
- Safe retry requires evidence the provider did not accept or a verified provider idempotency contract.
- Timeout/malformed response = ambiguous → stable-reference reconciliation before any repeat submission.
- Retry = exponential delay + bounded jitter; persist next `scheduled_at`; `Retry-After` is minimum.
- Safe retry exhaustion → dead letter. Unresolved ambiguity exhaustion → manual review.
- Check `/api/v1/jobs`, `/api/v1/invoices/{id}/events`, `/api/v1/metrics`, `/api/v1/workers/health`.
- Start processes separately: mock `:8010`, API `:8000`, worker `python -m app.worker`.
- No Marmin live adapter, high-availability deployment, lease renewal, or production-scale benchmark. API-key auth/scopes were added in Phase 6.

## Phase 8 testing and performance

- Test DB is `invoiceguard_test`; never aim tests at `invoiceguard_dev`. Migration rebuild was scoped to test DB only.
- `pytest`: latest Phase 10 validation refresh 66 passed in 43.40 s; source coverage 80% overall (worker 58%, provider submissions 25%).
- Vitest: 7 tests; checks API client, cents arithmetic, public navigation, Escape, theme, and protected gate. Not full E2E.
- OpenAPI operations: 16. Loopback benchmark same-key concurrency 100: 100 HTTP 201, 1 invoice/job/idempotency claim, 99 replays.
- At concurrency 100: mean 799.41 ms, p50 801.60 ms, p95 1,184.93 ms, p99 1,187.59 ms, throughput 70.42 req/s. One local run, not capacity/SLO.
- Responsive: 20 route patterns × 8 widths = 160 no-overflow checks after mobile flex-gap fix.
- Production frontend build: JS 412.92 kB raw / 123.23 kB gzip; CSS 66.65 kB raw / 13.71 kB gzip. No LCP/INP/CLS measurement.
- `npm audit`: zero reported vulnerabilities; Python scanners absent. No security certification.
- `APP_ENV=production` fails closed until live provider/worker support exists. No live Marmin, deployment or compliance claim.

## Phase 9 deployment quick revision

- Browser HTTPS → managed reverse proxy → FastAPI serves React and `/api`; browser never connects directly to PostgreSQL.
- Inside a container, `localhost` means that container. Compose/Render peers communicate over private service DNS.
- Docker image is a packaged blueprint; container is one process instance. Named volume survives container recreation.
- Multi-stage build keeps npm/build tooling out of runtime; app process drops to non-root UID.
- Compose starts Postgres, locked migration, API, worker and isolated mock provider; no `down -v` unless deleting local data.
- GitHub Actions checks backend with PostgreSQL plus frontend typecheck/lint/tests/build using read-only token permissions.
- Render free Postgres expires after 30 days, free web suspends and worker/private services cost money. Full demo is estimated at about $27.55/month at researched minimum compute/storage rates; verify dashboard quote.
- No Docker image built, CI run on GitHub, cloud resource provisioned or deployment URL verified.
# Phase 6 quick revision

- **AuthN:** API key proves machine identity. **AuthZ:** scopes determine allowed action. 401 invalid identity, 403 insufficient scope.
- **Tenant:** derived server-side from credential; every object query includes tenant ownership.
- **API key:** random high entropy; one-time visible, SHA-256 digest at rest, expiry/revoke; don't log.
- **HMAC:** integrity/authenticity under shared secret; raw body must be verified; use constant-time compare.
- **Replay:** timestamp window limits freshness; unique provider/account/event identity dedupes redelivery; conflicting digest is rejected.
- **Inbox:** insert commits before acknowledgement; worker processes later in a DB transaction.
- **Ordering:** mock revisions test stale update guard. Real Marmin docs use latest-state behavior; no mock revision claim.
- **Limits:** 1 MiB general body, 64 KiB webhook default, pagination max, in-process token buckets (not distributed).
- **Protocol:** Mock uses timestamp+event ID+raw bytes and hex; Marmin current docs use raw body only, Base64, `X-HMAC-Signature`.
- **Checkpoint:** no mastery claimed until you explain each concept using our behavior.

## Phase 7 frontend

- **React:** components are functions; props pass inputs; state changes trigger rerender.
- **Routing:** React Router maps URLs to public/workspace layouts; backend still authorizes.
- **Server state:** TanStack Query reads/polls API-owned invoices/jobs/metrics; local form input stays in component state.
- **Credential:** API key lives in React memory only; reload clears it. Backend scope and tenant checks are authoritative.
- **Money:** decimal string → BigInt cents/milli-units for UI estimate; backend Decimal validates actual total.
- **Safe submission:** no automatic retry for invoice POST; stable idempotency key per user intent.
- **Responsive:** Grid/Flexbox collapse; mobile sidebar becomes drawer; table scrolls horizontally; reduced-motion respected.
- **Known verification gap:** local browser route smoke exists, but there is no Playwright E2E or full authenticated workspace/accessibility audit. Vite build now passes using the WASM Rollup package.
