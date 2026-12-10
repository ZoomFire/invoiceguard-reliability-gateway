# Verified resume material

## Product Engineer

**InvoiceGuard — Independent Portfolio Project** | Python, FastAPI, PostgreSQL, SQLAlchemy, React, TypeScript

Repository: https://github.com/ZoomFire/invoiceguard-reliability-gateway

- Built a typed FastAPI invoice gateway with PostgreSQL-backed idempotency and atomic invoice/job persistence; one 100-client local burst returned 100/100 successes, created one invoice/job, and replayed 99 requests.
- Implemented a PostgreSQL-backed worker with `SKIP LOCKED`, expiring leases, fencing tokens, bounded retries, and reconciliation; integration tests validated mock timeout recovery without duplicate provider submission.
- Secured tenant APIs with scoped API-key digests and HMAC-signed webhook processing, adding deduplication, replay-window validation, and ordering guards tested across automated security and concurrent-delivery scenarios.
- Shipped a React/TypeScript product site and key-gated operations workspace; verified 66 backend and 7 frontend tests, 80% statement coverage, and a 1,185-ms p95 on one local 100-client same-key burst.

Metric context: the p95 figure rounds 1,184.93 ms from a single loopback benchmark at 100 concurrent clients using one idempotency key. Throughput was 70.42 responses/s in that run; neither value is a production SLO or capacity claim.

## Backend Engineer

**InvoiceGuard — Independent Portfolio Project** | Python, FastAPI, PostgreSQL, SQLAlchemy

- Designed FastAPI and PostgreSQL invoice workflows using decimal-safe values, tenant-scoped constraints, idempotency fingerprints, and atomic persistence for invoices, submissions, jobs, and audit records.
- Built PostgreSQL worker claiming with `SKIP LOCKED`, expiring leases, fencing tokens, backoff, and reconciliation; validated competing workers and mock-provider failure paths with integration tests.
- Implemented API-key digests/scopes and HMAC-signed webhook inbox processing with deduplication and revision guards; documented that real-provider compatibility and production deployment are not yet verified.
- Verified 66 PostgreSQL-backed tests and 80% source statement coverage locally; a synthetic 100-request replay benchmark preserved one invoice/job/claim, without implying production capacity.

## Full-Stack Engineer

**InvoiceGuard — Independent Portfolio Project** | React, TypeScript, FastAPI, PostgreSQL

- Developed a React 19 and TypeScript product experience with public product pages, a gated operations workspace, typed API calls, query-driven server state, theme support, and responsive layouts.
- Connected the workspace to FastAPI invoice, job, audit, recovery, queue-metric, and worker-health APIs while keeping API credentials in memory and avoiding a shared public demo key.
- Added component/API-client tests, TypeScript checks, linting, and a production Vite build; 7 frontend tests passed locally alongside 66 backend tests.
- Prepared multi-stage Docker, Compose, GitHub Actions, and Render configuration; container execution and hosted deployment remain blocked pending Docker and repository/cloud access.

Do not state that InvoiceGuard is deployed, used by customers, affiliated with Marmin, tax-certified, or capable of a measured million invoices/day.

## LinkedIn project description

Built an independent portfolio project exploring reliable e-invoicing integrations. InvoiceGuard combines a typed FastAPI API, PostgreSQL persistence and idempotency, a durable worker with retry/reconciliation paths, scoped API keys, signed mock webhooks, and a React/TypeScript product experience. Verified locally with 66 backend tests, 7 frontend tests and 80% backend statement coverage. Provider integration is a local mock; cloud deployment is not yet verified.

## GitHub repository description

Independent portfolio project: a FastAPI/PostgreSQL invoice integration gateway demonstrating idempotency, durable workers, provider reconciliation, scoped API keys, signed mock webhooks, and a React/TypeScript product UI.

## Recruiter introduction

“I’m a Product Engineer candidate who enjoys joining backend correctness with usable product workflows. I built InvoiceGuard to study failure-safe financial integrations and verified its local behavior with PostgreSQL-backed concurrency and recovery tests. I’m careful to distinguish a tested mock workflow from a real provider or production deployment, and I’m using the project to deepen my understanding of the tradeoffs.”
