# InvoiceGuard capability matrix (Phase 10 audit)

Audit date: 2026-12-10 (Asia/Kolkata). “Verified” refers to repository tests or local demonstrations, not production deployment. Public remote [`origin`](https://github.com/ZoomFire/invoiceguard-reliability-gateway) currently points to `main` at `770c5cd`, containing Phases 8–9; Phase 10 audit edits in this worktree remain uncommitted. See the [current architecture atlas](PHASE_10_ARCHITECTURE_ATLAS.md) for source-backed component and data-flow diagrams.

| Capability | Status | Source of truth | Evidence | Deployment status / boundary |
|---|---|---|---|---|
| Versioned REST API and validation | Implemented and verified | [API router](../app/api/v1.py#L196), [schemas](../app/schemas/invoice.py), [app factory](../app/main.py#L38) | 16 OpenAPI operations recorded in Phase 8; `tests/test_api.py` and full suite | Local API only; no cloud URL |
| Invoice and line-item relational schema | Implemented and verified | [models](../app/db/models.py#L112), [initial migration](../alembic/versions/20261209_01_initial_invoice_schema.py) | `tests/test_database.py`; PostgreSQL integration suite | Local PostgreSQL; migrations through revision 07 |
| Decimal amounts and database precision | Implemented and verified | [invoice schemas](../app/schemas/invoice.py), [invoice repository](../app/repositories/invoices.py#L89) | Validation/NUMERIC and transaction tests in `tests/test_api.py`, `tests/test_database.py` | Tax behavior is demo arithmetic, not regulatory compliance |
| Scoped idempotency and response replay | Implemented and verified | [canonicalization](../app/services/idempotency.py#L15), [atomic repository operation](../app/repositories/invoices.py#L135), [service](../app/services/invoices.py#L13) | `tests/test_idempotency.py`; Phase 8 isolated 100-request run recorded one invoice/job/claim and 99 replays | PostgreSQL-local; external exactly-once effects are not promised |
| API key authentication and permission scopes | Implemented and verified | [auth](../app/core/auth.py#L33), [route dependencies](../app/api/v1.py#L219) | `tests/test_security_webhooks.py`: missing/expired/revoked keys, scopes, quota, tenant isolation | No user signup, sessions, or key-issuance UI |
| Tenant-filtered data access | Implemented and verified for tested queries | [repositories](../app/repositories/invoices.py), [auth principal](../app/core/auth.py#L24) | Cross-tenant denial tests in `tests/test_idempotency.py` and `tests/test_security_webhooks.py` | Application-level filtering; no PostgreSQL RLS |
| Durable invoice/job enqueue transaction | Implemented and verified | [invoice repository](../app/repositories/invoices.py#L135), [models](../app/db/models.py#L186) | `tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work`; rollback test | Local PostgreSQL; not hosted |
| Worker leases, claim locking, fencing | Implemented and verified for deterministic paths | [job repository](../app/repositories/jobs.py#L349), [worker](../app/worker.py#L90) | `tests/test_provider_integration.py` worker claim/lease tests | One synchronous job per worker process; crash/soak in production not exercised |
| Provider adapter contract and failure simulation | Implemented and verified against mock | [contract](../app/providers/contracts.py#L61), [HTTP mock adapter](../app/providers/mock_marmin.py#L19), [mock service](../mock_provider/main.py#L197) | `tests/test_provider_integration.py`; simulator has success, validation, timeout, rate-limit, unavailable, malformed, duplicate scenarios | Real Marmin integration is planned/blocked; no real provider request |
| Retry and timeout reconciliation | Implemented and verified against mock | [worker](../app/worker.py#L172), [retry scheduler](../app/worker.py#L203), [provider adapter](../app/providers/mock_marmin.py#L27) | After-acceptance timeout and safe retry tests in `tests/test_provider_integration.py` | Provider lookup/idempotency semantics remain provider-specific and unverified |
| Signed webhook receipt, deduplication, ordering | Implemented and verified for local mock protocol | [receiver](../app/api/v1.py#L126), [signature helper](../app/core/webhook_signatures.py), [inbox repository](../app/repositories/webhooks.py#L31) | `tests/test_security_webhooks.py` covers signature, replay, dedupe, ordering, delivery and storage failure | Not a Marmin-compatible contract; no hosted callback verified |
| React public site and gated workspace | Partially verified | [route shell](../web/src/main.tsx), [pages](../web/src/pages/PublicPages.tsx), [workspace](../web/src/pages/WorkspacePages.tsx), [API client](../web/src/api.ts) | 7 Vitest tests, TypeScript, ESLint, production Vite build; earlier local browser smoke documented | No public deployment; connected-key operator flows not browser-E2E verified |
| Audit trail, queue metrics, worker heartbeat | Implemented and tested for local paths | [job repository](../app/repositories/jobs.py), [API operations](../app/api/v1.py#L368) | PostgreSQL tests and recorded worker demonstration | No hosted metrics backend, alerting, or SLO |
| Dockerfile and Compose topology | Implemented, not execution-verified | [Dockerfile](../Dockerfile), [Compose](../docker-compose.yml) | YAML formatting/syntax check only | Docker CLI absent; image build, health, volume persistence unverified |
| GitHub Actions CI | Implemented; failure diagnosed, fix awaits rerun | [workflow](../.github/workflows/ci.yml) | Public run `48497214482`: frontend passed; backend had 64 pass/2 fail because tests assumed local port 55432 instead of GitHub service port 5432. Replaced with unused ephemeral port; focused tests 2/2 and local suite 66/66 pass. | Workflow is active on GitHub; fixed commit has not yet produced a new CI result; no deployment job |
| Render portfolio topology | Implemented, not deployment-verified | [Blueprint](../render.yaml), [architecture](DEPLOYMENT_ARCHITECTURE.md) | YAML formatting/syntax check only | No account resources, billing approval, or deployment URL |
| Production provider mode | Blocked by intentional fail-closed validation | [settings](../app/core/config.py#L41) | `tests/test_config_security.py` | Production intentionally refuses startup until real adapter and worker policy exist |
| Real Marmin adapter and contract verification | Blocked | [provider research](MARMIN_INTEGRATION_RESEARCH.md), [provider contract](../app/providers/contracts.py) | No real credentials, sandbox request, or contract test | Requires official provider access, contract confirmation and synthetic sandbox validation |
| Shared multi-instance quotas, circuit breaker and hosted alerting | Planned for a production-capable deployment; not implemented | [known limitations](KNOWN_LIMITATIONS.md), [readiness review](PRODUCTION_READINESS.md) | None claimed | Must be designed against real provider quotas and measured workload |
| One million invoices/day | Hypothetical system-design exercise only | [system design practice](../learning/12-system-design.md) | No load test at this rate | Not an InvoiceGuard capability or benchmark |

## Test and performance evidence snapshot

- Latest local backend run after the CI portability fix: **66 passed**, 0 failed (44.60 seconds), after checking both configured test URLs resolve to loopback database `invoiceguard_test`. The first GitHub Actions run had 64 passed and 2 outage-test failures due to fixed-port assumptions; the corrected commit awaits a GitHub rerun.
- Phase 10 queried the current app OpenAPI schema and counted **16 operations**.
- Backend source statement coverage, reconfirmed in the Phase 10 run: **80%** (1,946 statements; 389 missed).
- Frontend: **7 passed** across two Vitest files; typecheck, lint, and production Vite build passed in the Phase 10 audit (JS 412.92 kB, 123.23 kB gzip; CSS 66.65 kB, 13.71 kB gzip).
- Recorded local same-key load check: 100/100 HTTP 201 responses, one durable invoice, one job, one idempotency record, and 99 replay responses. It is not a production throughput claim.
- No Docker image, cloud service, deployed application URL, or real provider operation has been verified. The GitHub repository URL is verified; first CI run failed on two now-corrected test assumptions, and rerun evidence is pending.

## Phase completion audit

| Phase | Repository evidence | Audit conclusion |
|---|---|---|
| 0–2 | Initial API/database implementation, migrations, tests, and learning notes in history and current tree | Implemented; historical claims need the current test report for verification |
| 3 | Idempotency service/repository/tests and recorded concurrency demonstrations | Implemented and test-verified locally |
| 4 | Provider contract, mock adapter, persistent submissions and tests | Implemented and mock-verified; real provider is not implemented |
| 5 | PostgreSQL durable jobs, worker, leases, retries, reconciliation, audit and tests | Implemented and deterministic local paths verified; no production chaos/scale claim |
| 6 | API-key auth/scopes, tenant mappings, signed mock webhook inbox and tests | Implemented and locally test-verified; provider protocol is mock-only |
| 7 | React/TypeScript product site and workspace, tests, build and browser smoke report | Implemented; local checks verified; no hosted or full browser E2E |
| 8 | Benchmarks, hardening, reports and test/coverage scripts | Implemented; bounded local evidence exists, not a capacity guarantee |
| 9 | Docker, Compose, CI and Render configuration plus deployment docs | Configuration implemented; container/cloud execution blocked and unverified |

Status language follows the requested categories: implemented and verified; implemented but not verified; partially implemented/verified; planned; or blocked. “Phase completion” above means artifacts and local evidence exist; it does not mean every requested production acceptance criterion has passed.
