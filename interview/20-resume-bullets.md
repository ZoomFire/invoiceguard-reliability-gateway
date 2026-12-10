# Verified resume material

## Product Engineer

**InvoiceGuard — Independent Portfolio Project** | Python, FastAPI, PostgreSQL, SQLAlchemy, React, TypeScript

Repository: https://github.com/ZoomFire/invoiceguard-reliability-gateway

- Built a typed FastAPI invoice gateway with PostgreSQL-backed idempotency and atomic invoice/job persistence; one bounded local 100-client burst returned 100 successes, creating one invoice/job and replaying 99 requests.
- Implemented PostgreSQL workers with `SKIP LOCKED`, expiring leases, fencing tokens, and bounded retries; integration tests cover six simulated provider failures, including timeout reconciliation before safe resubmission across retries.
- Secured tenant APIs with scoped API-key digests and HMAC-signed webhook processing; automated tests verify deduplication, replay-window validation, event ordering, delivery persistence, and isolation between distinct tenant accounts.
- Shipped a React/TypeScript product site and gated workspace; verified 67 backend and 7 frontend tests, 80% local coverage, plus one local 100-client burst measuring 1,939-ms p95 latency.

Metric context: the p95 figure rounds 1,938.65 ms from the Dec 10 single loopback benchmark at 100 concurrent clients using one idempotency key; throughput was 43.32 responses/s. An earlier run measured 1,184.93 ms p95 and 70.42 responses/s. Neither run establishes a production SLO or capacity claim.

Evidence: atomic creation and same-key concurrency are covered by `tests/test_idempotency.py::test_concurrent_same_key_creates_one_invoice_and_replays_other_responses` and `tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work`. Provider timeout recovery is covered by the three timeout/malformed-response tests in `tests/test_provider_integration.py`; six simulated failure cases are summarized in [the capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md). Auth/webhook claims map to `tests/test_security_webhooks.py`; current test totals and benchmark details are in [the test report](../docs/TEST_REPORT.md) and [load report](../docs/LOAD_TEST_REPORT.md).

## Backend Engineer

**InvoiceGuard — Independent Portfolio Project** | Python, FastAPI, PostgreSQL, SQLAlchemy

- Designed FastAPI and PostgreSQL invoice workflows using decimal-safe values, tenant-scoped constraints, idempotency fingerprints, and atomic persistence for invoices, submissions, jobs, and audit records.
- Built PostgreSQL worker claiming with `SKIP LOCKED`, expiring leases, fencing tokens, backoff, and reconciliation; validated competing workers and mock-provider failure paths with integration tests.
- Implemented API-key digests/scopes and HMAC-signed webhook inbox processing with deduplication and revision guards; documented that real-provider compatibility and production deployment are not yet verified.
- Verified 67 PostgreSQL-backed tests and 80% source statement coverage locally; a synthetic 100-request replay benchmark preserved one invoice/job/claim, without implying production capacity.

## Full-Stack Engineer

**InvoiceGuard — Independent Portfolio Project** | React, TypeScript, FastAPI, PostgreSQL

- Developed a React 19 and TypeScript product experience with public product pages, a gated operations workspace, typed API calls, query-driven server state, theme support, and responsive layouts.
- Connected the workspace to FastAPI invoice, job, audit, recovery, queue-metric, and worker-health APIs while keeping API credentials in memory and avoiding a shared public demo key.
- Added component/API-client tests, TypeScript checks, linting, and a production Vite build; 7 frontend tests passed locally alongside 67 backend tests.
- Prepared multi-stage Docker, Compose, GitHub Actions, and Render configuration; container execution and hosted deployment remain blocked pending Docker and repository/cloud access.

Do not state that InvoiceGuard is deployed, used by customers, affiliated with Marmin, tax-certified, or capable of a measured million invoices/day.

## LinkedIn project description

Built an independent portfolio project exploring reliable e-invoicing integrations. InvoiceGuard combines a typed FastAPI API, PostgreSQL persistence and idempotency, a durable worker with retry/reconciliation paths, scoped API keys, signed mock webhooks, and a React/TypeScript product experience. Verified locally with 67 backend tests, 7 frontend tests and 80% backend statement coverage. Provider integration is a local mock; cloud deployment is not yet verified.

## GitHub repository description

Independent portfolio project: a FastAPI/PostgreSQL invoice integration gateway demonstrating idempotency, durable workers, provider reconciliation, scoped API keys, signed mock webhooks, and a React/TypeScript product UI.

## Recruiter introduction

“I’m a Product Engineer candidate who enjoys joining backend correctness with usable product workflows. I built InvoiceGuard to study failure-safe financial integrations and verified its local behavior with PostgreSQL-backed concurrency and recovery tests. I’m careful to distinguish a tested mock workflow from a real provider or production deployment, and I’m using the project to deepen my understanding of the tradeoffs.”
