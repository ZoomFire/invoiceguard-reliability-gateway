# Phase 5 known limitations

- The only runnable provider adapter is a local mock. There is no live Marmin client or claim about its idempotency, lookup consistency, or retry semantics.
- A provider-side effect cannot be atomically committed with PostgreSQL. Reconciliation reduces uncertainty; arbitrary external providers can still make duplicate avoidance impossible without their cooperation.
- One synchronous worker handles one job at a time; there is no async pool, lease renewal, or horizontal-load benchmark.
- The current API uses one fixed demo tenant and has no authentication or authorization. Operator retry routes only run in development/test and are not production controls.
- Heartbeat and queue metrics are diagnostic snapshots, not a full monitoring/alerting platform. Throughput rates, histograms, provider-specific circuit breakers, and dashboards are absent.
- Retry scheduling stores one current job row rather than an immutable attempt table. Audit events preserve transitions, but retention, privacy, and partitioning are future design work.
- Provider lookup may be eventual or unavailable. After bounded inconclusive reconciliation, the system stops automated action and requires manual review.
- Graceful shutdown does not interrupt a synchronous HTTP call. Lease length must exceed the adapter timeout; production execution needs renewal and orchestration coordination.

---

## Phase 6 addendum

- No live Marmin adapter, secret provisioning, sandbox contract test, regulatory payload conversion or Marmin-specific webhook parser.
- Mock webhook secret is one environment-configured shared key, not encrypted per integration in a secrets manager. Production should support account-specific secret rotation.
- Local mock protocol uses timestamp + event ID + raw body and hex signature; Marmin uses raw body only and Base64 `X-HMAC-Signature`.
- Webhook inbox cleanup/retention, dead-letter inspection API and operator re-drive command are not implemented. Failed normalized records remain persisted.
- Mock sender persists event and delivery attempts, retries up to three times during the synchronous simulator call, but has no independent durable retry worker after its own process crash.
- API/event rate limits are per-process. Multi-instance deployments need shared rate limiting and abuse telemetry.
- Tenant isolation is enforced in application queries, not PostgreSQL RLS.
- No browser dashboard authentication, sessions, JWT or OAuth. No CORS allowlist is configured because no browser frontend exists.
- No CSP/XSS frontend controls; there is no HTML rendering surface.
- Full OWASP review, fuzzing, penetration testing, dependency vulnerability scan, secret manager integration and production incident runbooks remain deployment tasks.

## Phase 7 frontend

- The browser UI is a local portfolio frontend. No signup, sessions, OAuth, key-issuance UI, or persistent browser key storage is implemented.
- The backend has no tenant-scoped webhook inbox listing endpoint or per-invoice provider-submission detail endpoint; the UI explicitly discloses the webhook browsing gap.
- Mock-provider simulation requires a connected scoped key. No production provider transaction is performed and no safe public out-of-order-event injection route exists.
- The React/TypeScript sources pass `tsc -b`, but Vite dev/build could not start because Windows Application Control blocked `@rollup/rollup-win32-x64-msvc`. Browser visual checks, screenshots, E2E and production bundle verification are outstanding.
- External Google Fonts need network access; system font fallbacks are defined.
- Production hosting still requires HTTPS, CSP/security headers, deliberate CORS, session/key operations policy, multi-process rate limiting, and deployment review.
