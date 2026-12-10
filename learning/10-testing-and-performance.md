# Phase 8 — Testing and performance, from zero

## Lesson 1: Why test a program that already runs?

**Software testing** compares expected behavior with actual behavior using repeatable inputs. A bug is a mismatch that matters to a user or system invariant. A test case contains setup, action, expected result, and assertions. A test suite groups cases; fixtures create a known starting state.

InvoiceGuard example: expected behavior for 100 simultaneous requests with one idempotency key is 100 successful/replayed responses but exactly one invoice, one job, and one idempotency claim. A green HTTP status alone would not prove duplicate safety.

Hinglish: app ka “mere laptop par chal gaya” ek snapshot hai. Automated test baar-baar wahi scenario chala kar check karta hai ki invoice, job aur paisa expected state me hain. Analogy: ATM sirf screen par “success” dikhaye ye enough nahi; account balance bhi sahi hona chahiye.

Companies use tests before deploy so a change in one service does not silently break checkout, billing, or recovery. Without tests, developers rely on memory/manual clicking; edge cases and race conditions repeat in production. Tradeoff: tests cost time and can be flaky or brittle if they assert implementation details rather than behavior.

### Expected vs actual, assertions and test design

- **Assertion:** executable statement that actual equals expected (pytest `assert`, Vitest `expect`).
- **Positive test:** valid invoice is accepted.
- **Negative test:** float amount or missing idempotency key is rejected.
- **Boundary test:** quantity `0`, maximum page size, body size at/over limit.
- **Equivalence partition:** many similar valid currencies can share representative tests; invalid currencies form a separate class.
- **Regression test:** preserve a test for a bug once found. The narrow mobile flex-gap issue now has a repeatable viewport sweep; unsupported production settings now have fail-closed tests.
- **Deterministic test:** same setup yields same outcome. Flaky tests depend on timing/order/network luck; use controlled clocks, synthetic providers and explicit DB state.
- **Smoke test:** checks the main route starts/responds. **Sanity test:** focused check after a narrow change. **Acceptance test:** verifies the user-visible requirement, such as no workspace data without a key.

### Testing pyramid and evidence levels

Many quick unit tests → fewer database/API integration tests → fewer real socket/provider tests → a small critical browser E2E suite. Unit tests are cheap but cannot prove PostgreSQL locking. Integration tests catch schema/transaction behavior but not every real browser issue. E2E tests exercise a journey but can be slower and less diagnostic. Contract tests compare both sides to an agreed provider schema; InvoiceGuard's mock HTTP tests are not a Marmin contract test. Component tests verify rendered user behavior without running a full server.

Thousands of tests do not automatically imply reliability: they might all assert the same easy path, mock away a database constraint, or miss the actual invariant. Ask what failure each test would catch.

## Lesson 2: Pytest and backend fixtures

`pytest` discovers `test_*.py`, runs test functions, and reports failed assertions. A fixture (`tests/conftest.py:database`) prepares a PostgreSQL engine/session and clears only the separate `invoiceguard_test` schema before each test. Fixture scope controls reuse; per-test scope maximizes isolation, while module/session scope can leak mutable state. A parametrized test reuses one assertion across values. A monkeypatch changes a dependency temporarily and restores it after the test.

Mock = programmable stand-in; stub = canned answer; fake = simplified working implementation; spy = records calls. Use them for deterministic branching, not as proof of a Postgres `SKIP LOCKED` lock. `FastAPI TestClient` runs ASGI in-process. The worker/provider integration tests also start separate loopback Uvicorn services and use HTTPX, so they cross a real socket boundary.

The current regression command passed **62 tests** in **34.32 seconds** after rebuilding the isolated test schema. Coverage.py executed **1,936** application/mock-provider statements; **80%** ran in that suite. Worker coverage is 58% and provider-submission coverage 25%, so important untested branches remain. Code coverage counts executed lines; it does not prove assertions are meaningful.

## Lesson 3: PostgreSQL and financial correctness

PostgreSQL integration tests are required for PostgreSQL-specific behavior: `NUMERIC`, JSONB, named constraints, `INSERT ... ON CONFLICT`, transactions and `FOR UPDATE SKIP LOCKED`. SQLite cannot prove these semantics. Test isolation means a test never falls back to `invoiceguard_dev`; after the Phase 8 run, the DB URL was checked by database name (`invoiceguard_test`) and the migration schema was rebuilt only there.

Invoice totals are calculated using Python `Decimal`, an explicit half-up cent rounding rule, and PostgreSQL `NUMERIC`. The browser's estimate uses integer cents and milli-quantity. `float` is approximate binary math and is rejected for money inputs. These calculations implement a demo rule, not tax law.

## Lesson 4: Performance engineering

**Latency** is time for one operation; **throughput** is completed operations per time; **concurrency** is overlapping in-flight work. Average is the sum divided by requests and can hide a slow tail. **p95** is the value at/below which 95% of measured requests completed; p99 is more tail-sensitive but noisy with small samples. A bottleneck is the constrained resource (CPU, DB connection, lock, network, or provider); saturation occurs when it cannot accept more work without queueing/errors.

Measured local loopback burst: 100 same-key HTTP POSTs in one short burst → **70.42 responses/s, mean 799.41 ms, p50 801.60 ms, p95 1,184.93 ms, p99 1,187.59 ms**. PostgreSQL verified one invoice/job/claim and 99 replay responses. Thirty authenticated list GETs had mean 13.11 ms, p95 14.38 ms. These are one-run laptop observations, not production limits or an SLO. A fast response with duplicated financial records is a failed system.

Load testing increases concurrency/workload deliberately. Stress testing pushes toward failure. Spike testing jumps load suddenly. Soak testing holds load long enough to expose leaks/queue buildup. Capacity testing finds a safe bound. Locust is not installed, so no Locust, soak or production capacity claim was made.

## Lesson 5: Database and frontend performance

An index is an ordered lookup structure: it can reduce rows scanned and sorting, but costs disk, memory and write work. Composite index order should match query filters/order. `EXPLAIN ANALYZE` executes the query and reports actual plan/time; use only read-only SQL on test data. Earlier 10k-row local plan notes are in `docs/TEST_REPORT.md`, but no Phase 8 index was added because no current bottleneck was measured.

The frontend build contains one JS chunk **412.92 kB raw / 123.23 kB gzip** plus **66.65 kB raw / 13.71 kB gzip CSS**. No Lighthouse or Core Web Vitals (LCP, INP, CLS) were measured. Route code splitting might reduce first load, but needs a before/after browser measurement and should not remove purposeful interactions.

## Lesson 6: Observability, security and production

Logs are event records; metrics aggregate numeric behavior over time; traces link spans across services. InvoiceGuard logs request IDs and durations, and persists job/invoice audit events, but has no centralized collector, alerting, SLOs or paging. An **SLO** is a measurable reliability target; an **SLA** is a customer-facing commitment.

The live provider adapter is absent. A mock-default production deployment could accept durable work that no supported production worker can safely deliver. Settings now reject `APP_ENV=production` until a production provider/worker mode exists. This is fail-closed behavior, not a deployment pass.

## Source code map

- Test DB safety and cleanup: `tests/conftest.py:database`.
- Real Postgres API behavior: `tests/test_database.py`, `tests/test_idempotency.py`.
- Provider/worker retry and lease: `tests/test_provider_integration.py`, `app/worker.py:retry_delay_seconds`, `app/worker.py:InvoiceWorker.run_once`.
- Auth/webhook tests: `tests/test_security_webhooks.py`.
- Browser component tests: `web/src/api.test.ts`, `web/src/components/Shell.test.tsx`.
- Bounded HTTP benchmark: `scripts/benchmark_api.py:guarded_test_settings`, `scripts/benchmark_api.py:main`.
- Production-mode guard: `app/core/config.py:Settings.reject_unsupported_production_mode`.
- API wrapper no retry: `web/src/api.ts:request`.

## Ten practical exercises

1. **Run one unit test:** `python -m pytest tests/test_config_security.py -q`. Identify the input and the `ValidationError` assertion.
2. **Run a PostgreSQL test:** `python -m pytest tests/test_database.py::test_postgres_persists_invoice_and_related_items -q`. Query `invoiceguard_test` and explain what fixture clears before the next test.
3. **Run duplicate concurrency:** `python scripts/benchmark_api.py`. Explain why 100 successful responses can still mean one persisted invoice.
4. **Run a small load check:** the benchmark script includes a short concurrency ladder; Locust command is unavailable until Locust is installed in a future environment.
5. **Compare mean/p95:** use the 100-client row above. Explain why p95 is much higher than average.
6. **Inspect a query:** on test DB only, run the read-only `EXPLAIN (ANALYZE, BUFFERS)` example in `docs/DATABASE_OPTIMIZATION.md`.
7. **Inspect the website:** open `http://127.0.0.1:5173`, use browser DevTools Network/Performance, and separate initial bundle transfer from API calls.
8. **Run component tests:** `cd web; npm test`. Explain why jsdom is not a full browser.
9. **Read the bundle:** run `npm run build` and compare raw/gzip numbers above. Do not equate them to LCP.
10. **Investigate a worker failure:** inspect correlated `request_id`/`correlation_id`, job attempts, status, `scheduled_at`, audit events, and provider lookup result before deciding whether resubmission is safe.
