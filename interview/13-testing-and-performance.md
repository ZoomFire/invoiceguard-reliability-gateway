# Testing, debugging and performance

## How this repository tests behavior

The tests are organized around behavior boundaries rather than a large mocked unit-test layer:

| Boundary | Evidence in this repository | What it can establish |
|---|---|---|
| HTTP/API | `tests/test_api.py` | Status codes, validation envelopes, pagination, auth-visible behavior, and API response fields through FastAPI's test client. |
| PostgreSQL persistence | `tests/test_database.py`, `tests/test_idempotency.py` | Constraints, transaction rollback, persistence, tenant scope, and real concurrent transactions against PostgreSQL. |
| Provider/worker integration | `tests/test_provider_integration.py` | Durable queue lifecycle, lease fencing, retry classification, and ambiguous outcomes against a local mock HTTP provider. |
| Security/webhooks | `tests/test_security_webhooks.py` | API-key scopes/expiry, tenant isolation, signature validation, duplicate delivery, ordering, and receipt failure behavior. |
| Frontend | `web/src/**/*.test.*` | Seven Vitest assertions across two files; this is a small component/client test set, not end-to-end browser coverage. |

The `database` pytest fixture explicitly requires `TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL`, connects using those values, truncates application tables before the test, and disposes its engines afterward. Therefore tests can erase rows in the configured test database. The safe procedure is to inspect parsed settings first and confirm both URLs point to an isolated database named `invoiceguard_test`; never point them at `invoiceguard_dev` or production. The CI job supplies its own disposable PostgreSQL service and test database.

The CI workflow also checks Ruff, Pyright, installed dependency consistency, migrations from an empty schema, backend coverage, frontend type checking/lint/tests, and a production frontend build. A green workflow is evidence that these commands passed on the runner's pinned environment; it does not test deployment, Docker runtime behavior, a real payment provider, or production traffic.

## Reading the reported counts accurately

- The local Phase 10 report says **67 backend tests passed** and **80% statement coverage** (1,946 measured statements, 389 not executed). A later CI run had **67 backend tests** and **81% coverage** over a different denominator (2,112 statements, 399 missed). Those are separate environments and source snapshots; report each with its context instead of averaging them.
- The frontend report says **7 tests passed in 2 files**. Do not add that to the backend number without labeling the total as a sum of test cases across two runners; it is not a unified test-quality score.
- Coverage counts executed statements in the configured source set (`app,mock_provider`). It excludes frontend code and does not prove assertions are strong, requirements are complete, or untested failure paths are safe. For example, the local coverage summary identified lower worker and provider-submission coverage as areas for additional tests.
- Test names and assertions matter more than the headline count. A concurrency test that checks committed invoice rows and replay responses demonstrates a specific invariant; a passing count by itself does not.

## A reproducible local verification sequence

Use PowerShell from the repository root. First read the two test database settings without printing passwords, and verify they resolve to loopback PostgreSQL and database `invoiceguard_test`. Confirm the local test cluster is available and at the expected Alembic head. Then run:

```powershell
.\.venv\Scripts\python.exe -m coverage run --source=app,mock_provider -m pytest -q
.\.venv\Scripts\python.exe -m coverage report -m
npm --prefix web test
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web run build
```

This sequence is destructive to rows in the configured pytest database because the fixture truncates its tables. The dedicated test DB check is a precondition, not optional ceremony. CI uses PostgreSQL 16 and Node 22; the documented local measurements used PostgreSQL 18.7 and Node 26, so exact timing and coverage denominators need not match.

## What the API benchmark actually measures

`scripts/benchmark_api.py` runs the real FastAPI app on loopback, sends synthetic requests, times client-observed HTTP responses, checks invoice/job/idempotency row counts, and cleans its run-specific synthetic rows. The workload creates requests using the **same idempotency key** in each concurrent burst. Thus 100 successful responses mean one request created an invoice and 99 safely replayed the same result; they do not mean 100 distinct invoices per second.

The 2026-12-10 isolated local rerun at 100 clients recorded 1,306.86 ms mean latency, 1,938.65 ms p95, and 43.32 responses/s. It persisted exactly one invoice, one job, and one idempotency claim; the other 99 responses replayed. At 30 sequential samples, health averaged 5.81 ms (p95 5.76 ms), while authenticated invoice listing averaged 18.76 ms (p95 19.50 ms). These are single-run observations on one Windows laptop with the app, client, and PostgreSQL co-located. They include local scheduling and loopback overhead and are not an SLO, public-network result, sustained throughput figure, or production capacity claim.

To defend a benchmark in an interview, state (1) workload, (2) environment, (3) sample size and concurrency, (4) what latency includes, (5) the database invariant checked, and (6) the limits. For capacity planning, repeat trials under the same setup, include distinct-key and mixed workloads, ramp and soak tests, observe CPU/memory/connection pool/queue depth, and use production-like service separation. Those runs have not been performed here.

## Interview prompts

1. Why can two coverage reports of 80% and 81% both be correct?
2. What does the 100-client same-key test prove, and what does it not prove?
3. Why is a PostgreSQL-backed concurrency test stronger than mocking the repository for this invariant?
4. How would you expand the benchmark to estimate sustainable throughput without confusing idempotent replays with new invoice creation?

Answer these in your own words before marking this lesson practiced.

## Current evidence

Latest Phase 10 validation refresh: 67 backend PostgreSQL tests passed in 41.55 s; 80% statement coverage (1,946 measured statements; 389 missed); 7 frontend tests passed in two files. Frontend typecheck, lint and build passed in the prior Phase 9 verification. A 100-request same-key local benchmark verified one invoice/job/idempotency claim and 99 replays. Full limitations and environment are in [TEST_REPORT.md](../docs/TEST_REPORT.md).

The Dec 10 rerun at 100 concurrent same-key clients measured 1,306.86 ms mean, 1,938.65 ms p95 and 43.32 responses/s; it produced one invoice/job/claim and 99 replays. It is one local burst, not a production capacity or SLO measurement.

## Interview answer: what does 80% coverage mean?

“It means the measured Python statements were executed by the test suite under coverage. It does not say 80% of requirements are correct, and it does not measure untested infrastructure. Worker coverage is 58% and provider submissions are 25%, so I would prioritize failure-path tests there. Coverage should guide investigation, not become a quality target by itself.”

Hinglish: coverage batata hai test code line tak pahucha, ye nahi ki assertion useful tha ya production me sab safe hai.

## Metrics defense

- **Latency** is elapsed time per request; report workload, host and client overhead.
- **p95** means 95% observations were at or below that value in that sample; small samples make tails noisy.
- **Throughput** is completed requests/jobs per second over the measured interval, not peak capacity.
- **Error rate** must distinguish expected conflicts/replays from unexpected failures.
- **Benchmark boundary:** single Windows developer host, loopback Uvicorn/PostgreSQL, synthetic same-key request. Do not describe it as a production load test.
