# Current engineering limitations

This file describes the current repository state after Phases 0–9. “Implemented” means code exists; it does not imply a real provider, cloud deployment, production scale, or certification.

## Product and provider boundaries

- The only provider adapter is the local mock in `app/providers/mock_marmin.py`; no real Marmin credentials, sandbox calls, signed contract tests, or provider compatibility claim exist. InvoiceGuard is an independent portfolio project, not a Marmin product.
- Tax and invoice arithmetic demonstrate decimal-safe processing, not jurisdiction-specific tax compliance, fiscal signing, archival, or legal certification.
- API keys and tenant-scoped authorization exist, but there is no public signup, tenant onboarding, browser identity/session system, or self-service key issuance. The browser keeps an entered API key in memory; key administration uses local operator tooling.
- Tenant filtering is application-enforced; PostgreSQL row-level security is not configured. The sample/demo deployment model uses local or synthetic tenant data only.

## Reliability and operations

- PostgreSQL stores invoice state and the durable work queue. Each worker process handles jobs synchronously; lease renewal during long provider calls and an autoscaling policy are absent.
- A job row records current state and counters, while audit events record transitions. There is no append-only per-attempt table or configurable retention/partitioning policy.
- Reconciliation handles known ambiguous mock outcomes, but arbitrary providers may not offer sufficiently consistent lookup or idempotency semantics. Exactly-once external side effects cannot be guaranteed by a local database transaction.
- API/webhook quotas are process-local. Multiple API replicas need a shared rate limiter and abuse monitoring.
- Queue metrics and worker heartbeats are diagnostic database snapshots, not a hosted metrics backend, alerting, an SLO, or on-call operations.
- Webhook inbox deduplication and ordering protection are implemented; retention, operator-facing inbox browsing, and a general re-drive workflow are not.
- No backup/restore drill, multi-host failure experiment, long-duration soak, penetration test, or production incident exercise was performed.

## Frontend and security

- The React app has component/API-client tests and local route smoke evidence, but no Playwright E2E suite, full accessibility audit, or authenticated browser workspace flow verification.
- No account/session login or cross-site browser deployment exists. Current same-origin local/target architecture avoids a separately configured CORS integration; CORS policy for a future split-origin frontend remains a deployment decision.
- CSP, centralized secret rotation, and a full OWASP review remain outstanding. A Python dependency vulnerability scan was not completed; Ruff and Pyright are quality checks, not security scanners.

## Deployment and scale

- `Dockerfile`, Compose, GitHub Actions, and Render Blueprint exist. Docker image build/start is unverified. The public GitHub remote is configured; first Actions run passed frontend checks but failed two backend outage tests due to a fixed-port assumption. Tests now allocate an unused port and pass locally; GitHub rerun is pending. No cloud resource or verified deployment URL exists.
- `APP_ENV=production` intentionally fails closed because no real provider adapter and production-safe worker configuration exist. The Render plan is a portfolio target, not enterprise production architecture.
- The mock provider's planned persistent SQLite disk is single-writer state and limits horizontal scaling/zero-downtime replacement for that service.
- Performance numbers are bounded local experiments on a single host and synthetic workload. They do not establish production capacity, SLOs, or customer-facing latency.
