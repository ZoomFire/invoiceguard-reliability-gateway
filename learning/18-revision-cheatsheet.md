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
- No process lock, Redis lock, key expiry, or client-selected tenant. Tenant auth still missing; demo tenant fixed server-side.
- Local idempotency does not guarantee exactly-once external provider side effects; future outbox/jobs and reconciliation are required.
- No tenant authentication, live provider adapter, dashboard, rate limiting, or tax compliance yet.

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
- No Marmin live adapter, auth, HA, lease renewal, or production-scale benchmark.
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
- **Known verification gap:** tsc/lint pass; Rollup native module blocked; no browser render/screenshot/E2E claim.
