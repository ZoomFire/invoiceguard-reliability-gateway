# Test and verification report

## Automated tests

Command: `\.venv\Scripts\python.exe -m pytest -q`

Phase 2 baseline: **19 passed** against PostgreSQL 18.7. Phase 3 final suite: **32 passed**. Tests target only `invoiceguard_test`; the current fixture truncates `webhook_events`, `webhook_integrations`, `api_keys`, `worker_heartbeats`, `audit_events`, `processing_jobs`, `provider_submissions`, `idempotency_records`, `invoice_items`, and `invoices` before each test, then disposes runtime and owner pools. Never set test URLs to development or production databases.

Coverage includes API health/readiness/version, required/malformed/oversized idempotency headers, invoice create/retrieve/missing, schema/money validation, pagination, database migration/tables, NUMERIC precision, item relations, tenant-scoped reads, business uniqueness, same-key replay/mismatch, canonical hash normalization, line ordering, parallel same-key submissions, different tenants, distinct valid requests, full claim/invoice/item rollback, and database-down readiness.

## Type checking

Command: `npx --yes pyright`

Observed: **0 errors, 0 warnings, 0 informations** in standard mode, using `.venv` as configured in `pyproject.toml`. Workspace Pylance configuration remains `python.analysis.typeCheckingMode: standard`.

## Phase 2 live API and persistence baseline

- POST example invoice: HTTP 201; `total_amount`=`118.00`.
- SQL join returned header subtotal 100.00, tax 18.00, total 118.00 and one item line total 118.00.
- API was stopped and restarted; GET for the same UUID returned HTTP 200 with the same record.
- With PostgreSQL stopped: health 200, readiness 503, invoice read 503 with a standardized database-unavailable error. After starting PostgreSQL again, readiness returned 200 and the original invoice remained retrievable.
- 12 simultaneous HTTP POSTs with the same tenant/reference produced 1 HTTP 201, 11 HTTP 409, and exactly one matching database row. This validates unique-reference protection, not future idempotent response replay.

## Transaction and migration demonstrations

- Transaction demonstration: invoice count before 0; PostgreSQL rejected quantity 0 with `ck_invoice_items_quantity_positive`; after rollback invoice count remained 0.
- Alembic `20261209_01` and `_02` applied to dev and test. The dedicated test database was downgraded to base and upgraded to head again. Dev data was preserved.
- PostgreSQL isolation demo used two connections: Read Committed A saw 1 then 2 after B committed; Repeatable Read A saw 2 then 2 after B committed 3.

## Query-plan observation

On 10,000 synthetic invoice headers inside a transaction that was rolled back, the tenant/newest-page query used a sequential scan plus top-N sort before the composite index (observed execution 5.632 ms), then an index scan after it (0.085 ms). These are one-run local observations affected by cache and machine state, not a reproducible benchmark or general speedup claim.

## Static and source checks

`python -m compileall -q app tests scripts alembic` and `git diff --check` are also run; both pass.

## Phase 3 migration and idempotency results

- Alembic revision `20261209_03` (`idempotency_records`) applied to both `invoiceguard_dev` and `invoiceguard_test`; rerunning migrations made no further changes. Phase 2 development invoices were preserved.
- New key: first request returned HTTP 201 with `Idempotency-Replayed: false`. A real Uvicorn stop/start followed by the same request returned HTTP 201, `Idempotency-Replayed: true`, the same invoice ID `20fd3f8e-c2f4-43b9-96c6-c3f26e450184`, and an identical JSON response body.
- Same key + changed buyer data returned HTTP 409 and kept exactly one invoice/claim. Different key + same tenant/reference also returned HTTP 409; the losing claim rolled back.
- Injected a database-only invalid zero-quantity item after Pydantic validation; PostgreSQL rejected it, and invoice, item, and idempotency counts all remained zero. Retrying with the same key and valid invoice succeeded.
- Tenant scope test used the same key and reference in two internally selected tenant IDs; both were created independently. Public API exposes no tenant selector, and fetching the second tenant's invoice through the demo scope returned 404.
- Unsafe race lab synchronized two independent transactions after both `SELECT` checks: both saw zero, then two rows committed without a unique constraint. The random temporary test table was removed in `finally`.
- Two separate Uvicorn processes on `127.0.0.1:8000` and `:8001` shared the same PostgreSQL database. Across 20 same-key submissions, both processes returned HTTP 201, one response created the invoice and 19 replayed it; all responses shared one ID, and PostgreSQL contained one invoice plus one idempotency row.

Reproduce the two-process check from two PowerShell terminals (port 8000 is the normal dev server):

```powershell
$pgBin = (Resolve-Path .local\postgres\pgsql\bin).Path
$env:PATH = "$pgBin;$env:PATH"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

In the other terminal run `python scripts/demo_two_processes.py`; after it completes, stop the second process with Ctrl+C.

The live script verified rows with these parameterized queries:

```sql
SELECT count(*) FROM invoices WHERE reference_number = :reference;
SELECT count(*) FROM idempotency_records WHERE idempotency_key = :key;
```

## Live retry/concurrency measurements

`python scripts/demo_idempotency.py` targeted only `127.0.0.1:8000` and local `invoiceguard_dev`. Each case used one new key and business reference. “Prevented” = total attempts minus committed invoice rows for that reference. All requests returned 201; replay attempts were expected successes, not HTTP errors. Unexpected HTTP error rate was 0% in every case.

| Requests | Mode | Created | Replayed | Conflicts | Committed invoice rows | Prevented | Mean ms | p50 ms | p95 ms | p99 ms | Wall time | Throughput |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | Sequential | 1 | 9 | 0 | 1 | 9 | 69.25 | 46.48 | 289.47 | 289.47 | 0.693 s | 14.44 req/s |
| 10 | Concurrent | 1 | 9 | 0 | 1 | 9 | 443.09 | 494.35 | 561.60 | 561.60 | 0.567 s | 17.63 req/s |
| 50 | Concurrent | 1 | 49 | 0 | 1 | 49 | 606.91 | 599.80 | 812.32 | 923.48 | 0.934 s | 53.55 req/s |
| 100 | Concurrent | 1 | 99 | 0 | 1 | 99 | 962.52 | 1030.27 | 1238.91 | 1297.40 | 1.665 s | 60.06 req/s |

These are one-run local smoke measurements on one developer machine with HTTP client, Uvicorn and PostgreSQL co-located. Latencies include connection/client scheduling. They do not establish production capacity or scale linearly; database pool, threadpool, CPU, cache, and host load affect results. The measured run committed four invoice rows total, one for each case, with four matching idempotency records.

## Phase 4 provider integration results

- Alembic revisions `20261209_04` (provider submissions) and `20261209_05` (persisted Retry-After) applied to development and test databases.
- Full PostgreSQL suite: `python -m pytest -q` — **45 passed**.
- `python -m compileall -q app mock_provider tests scripts/demo_provider_integration.py` and `git diff --check` passed.
- Pyright was not available in this virtual environment (`No module named pyright`; no `pyright` or `basedpyright` command installed).
- Independent HTTP integration tests use a temporary SQLite file and a separate loopback Uvicorn server. They cover successful explicit submit, create-key replay without provider calls, after-accept timeout/status recovery, before-accept timeout/no resubmit, malformed response/status recovery, validation, 429 `Retry-After`, 503 outage, and mock external-reference deduplication.
- Live demo against the running local API and mock: `after_accept_timeout` returned an uncertain outcome, status lookup found `accepted`, and the same-key create replay reported `Idempotency-Replayed: true`. A second live `success` scenario returned accepted; status lookup remained accepted; replay was true.
- No Marmin sandbox account or credentials were provisioned, and no real-provider request was made.

## Phase 5 distributed worker verification

- Applied Alembic head `20261209_06` to development and test. Re-running migration commands produced no schema changes; both databases report the same head.
- Full PostgreSQL test suite: `.venv\Scripts\python.exe -m pytest -q` — **47 passed**.
- Dedicated durable worker/provider loopback suite: **15 passed**. Coverage includes atomic enqueue rollback, replay without duplicate jobs, database-only API status, `SKIP LOCKED` competing claims, expired lease recovery before/after external start, stale fencing rejection, backoff/jitter and delta/date `Retry-After` parsing, safe retry, malformed/timeout reconciliation, dead-letter/manual review, and state-checked operator recovery.
- Static/type checks: `npx --yes pyright` — **0 errors, 0 warnings**. `python -m compileall -q app mock_provider tests scripts` passed. `git diff --check` passed after trimming a trailing blank line.
- Separate-process live lab used the running API (`127.0.0.1:8000`), mock (`127.0.0.1:8010`), PostgreSQL, and `python -m app.worker`. A new invoice returned `queued`, then became `accepted`; its audit trail was `invoice.queued`, `job.claimed`, `job.external_started`, `invoice.accepted`. Metrics showed one completed job and a healthy worker heartbeat.
- `after_accept_timeout` live scenario returned to `accepted` through a reconciliation job. The mock recorded one new invoice and two HTTP calls (the original POST and status lookup); the seven audit events show queue, first claim/start, reconciliation scheduling, second claim/start, and acceptance. This is direct local mock evidence only.
- The mock database already contained prior Phase 4 demo records; the live measurement compared before/after counts and observed a delta of one provider invoice and two calls for the tested ambiguous submission.
- Bounded worker throughput comparison ran `python scripts/benchmark_worker.py` against local API/mock/PostgreSQL on Windows, Python 3.15.2, AMD Ryzen 7 4800H, 16 GB RAM, PostgreSQL 18.7. Dataset: two batches of ten valid synthetic invoices; synchronous mock success; one worker process for the first batch and two concurrent `--drain` processes for the second. The clock covers worker process startup through exit; latency is job-created to job-completed (including queue wait while the batch is enqueued).

| Worker processes | Jobs | Wall seconds | Jobs/s | End-to-end p50 ms | End-to-end p95 ms | Provider records | Provider HTTP calls |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 1.949 | 5.13 | 1624.94 | 1763.37 | 10 | 10 |
| 2 | 10 | 2.781 | 3.60 | 1965.40 | 2172.03 | 10 | 10 |

This single small sample showed two processes slower than one, likely dominated by process/database startup and small-batch overhead. It does not demonstrate a scaling benefit or capacity. Ten samples make p95 descriptive only; p99 was omitted as not meaningful. No retries or duplicate provider records occurred in either batch.
- No external provider call was made. No production throughput or reliability claim is inferred from these local mock experiments.
- Not run as a destructive/process-kill exercise: an actual OS-level worker kill mid-HTTP, simultaneous multi-process throughput benchmark, database outage during active worker execution, and 24-hour metric-rate calculation. The underlying lease/fencing and PostgreSQL concurrency transitions are covered by deterministic integration tests, but those tests are not equivalent to every operational chaos experiment.

## Phase 6 authentication and webhook verification

- Alembic revision `20261209_07` applied forward to the isolated test database and local development database. It adds API key metadata, provider-account tenant mappings, durable normalized webhook inbox records, and the invoice mock event revision. Existing business columns and values are unchanged; the new event revision defaults to zero.
- The test-only full schema rebuild was first found to fail on revision 06 downgrade because `queued` was omitted from the restored provider status constraint. The downgrade now preserves that valid status; `scripts/rebuild_test_schema.ps1` completed downgrade-to-base and upgrade-to-07 on `invoiceguard_test` only.
- Full PostgreSQL suite: `.venv\Scripts\python.exe -m pytest -q` — **59 passed, 0 failed, 0 skipped**. Phase 6 focused suite `tests/test_security_webhooks.py` contains **12 tests** for missing/invalid/expired/revoked keys, insufficient scopes/recovery denial, digest-only storage, quotas/body limits, cross-tenant reads and replay scope, signed callback tampering, concurrent/duplicate event delivery, timestamp skew, out-of-order protection, unresolved-reference retry exhaustion, an interleaved worker race, actual sender HTTP success and retry, and unreachable webhook storage returning 503.
- One local mock-provider delivery used two loopback Uvicorn services and PostgreSQL: sender made an actual HTTP request; receiver returned HTTP 202; sender observed one successful attempt; one normalized inbox event was then processed and invoice state changed. The sender and receiver used a synthetic test secret.
- A separate local simulation pointed the mock sender at an unused loopback port; it made and persisted **3 transport attempts**, then returned a failed delivery result. This verifies bounded sender retry behavior, not provider-wide reliability.
- Controlled unavailable-storage test used a non-listening loopback PostgreSQL port for the inbox repository. Receiver returned HTTP 503; no event was written to the healthy isolated test database.
- An unresolved event reference was attempted twice with a short deterministic clock advance and reached persistent `failed` status with `invoice_reference_unresolved`.
- Stale-update test applied a signed accepted event after worker lease claim but before outbound I/O. The worker's `mark_external_started` guard returned false, completed the skipped job and kept invoice `accepted`.
- `npx --yes pyright`: **0 errors, 0 warnings, 0 informations**. `python -m compileall -q app mock_provider scripts tests alembic` passed. `git diff --check` passed; Git emitted only expected LF-to-CRLF normalization notices on Windows.
- `python -m alembic check`: **No new upgrade operations detected** at revision 07.
- `.venv\Scripts\python.exe -m pip check`: **No broken requirements found**. `pip-audit` is not installed in the project environment. An isolated `uvx --from pip-audit pip-audit --help` attempt was blocked by Windows Application Control (OS error 4551), so no dependency vulnerability scan result is claimed. No security setting was bypassed.
- No real Marmin request was made. The mock signature, events, response statuses and revision fields are not proof of compatibility with Marmin.

## Phase 7 frontend engineering verification

- TypeScript: `npm run typecheck` in `web/` — **passed** (`tsc -b --pretty`).
- Lint: `npm run lint` in `web/` — **passed** (ESLint flat config with TypeScript and React Hooks rules).
- Formatting: Prettier ran across `web/src`, `web/index.html`, and frontend package/config files.
- Frontend dependency installation audited **174 packages, 0 vulnerabilities reported** by npm's install-time audit. This is the local npm audit output, not a separate third-party penetration review.
- Vite build: `npm run build` — TypeScript stage passed, then Vite failed loading `@rollup/rollup-win32-x64-msvc` because Windows Application Control blocked the native module (`ERR_DLOPEN_FAILED`). `npm run dev -- --host 127.0.0.1` was blocked by the same module. No workaround or policy bypass was attempted.
- Backend regression after frontend static-file integration: `.venv\Scripts\python.exe -m pytest -q` — **59 passed in 40.36 seconds**. Tests use the isolated test database; no production data was modified.
- Browser-based visual inspection, screenshots, frontend unit/component tests, browser integration/E2E, Lighthouse, and production bundle checks were not completed because the application could not be rendered through Vite on this host. Source-level route and interaction inventory is in [INTERACTION_AUDIT.md](INTERACTION_AUDIT.md).

## Phase 8 testing, performance and hardening

- Test DB safety preflight parsed connection URLs without printing credentials: development is `invoiceguard_dev`; test is distinct loopback `invoiceguard_test`. Test schema was downgraded from Alembic 07 to base and reapplied through `20261209_07`; development DB stayed at 07.
- Final backend regression after fresh test-schema rebuild: `.venv\Scripts\python.exe -m coverage run --source=app,mock_provider -m pytest -q` — **62 passed in 32.56 seconds**. `coverage report -m`: **80% total** (1,936 statements; 389 not executed). Hot spots still under-covered: worker 58%, provider-submission module 25%, jobs repository 74%. One Pydantic unsupported `Field(alias="page")` warning remains.
- `python -m compileall -q app mock_provider tests scripts alembic`, `.venv\Scripts\python.exe -m pip check`, and `git diff --check` passed. `ruff`, Pyright, Bandit and `pip-audit` are not installed; no result is claimed for them.
- Frontend: `npm test` — **7 passed** in two files; `npm run typecheck`, `npm run lint`, and `npm run build` passed. Production build: JS 412.92 kB (123.23 kB gzip), CSS 66.65 kB (13.71 kB gzip), index 1.27 kB (0.58 kB gzip). `npm audit --audit-level=low`: zero advisories across 228 installed packages at scan time.
- API OpenAPI exposes **16 operations**. The 30-request local loopback baseline and concurrency results are in `docs/BASELINE_REPORT.md` and `docs/PERFORMANCE_REPORT.md`.
- `python scripts/benchmark_api.py` used only `invoiceguard_test`, ephemeral Uvicorn/HTTPX, synthetic same-key invoices, and a loopback-only guard. At concurrency 100, 100/100 responses were 201; PostgreSQL showed 1 invoice, 1 job, 1 idempotency claim and 99 replays. The script cleaned its rows and temporary keys; a post-run query found no synthetic benchmark rows.
- Browser smoke loaded 20 public/workspace route patterns at 8 widths (160 checks), observed a mobile header overflow, removed the inherited mobile flex gap, and repeated the sweep with 160/160 no-overflow outcomes. Public menu, navigation, theme toggle and Escape close were exercised. Console warnings/errors were empty. Browser screenshots were inspected but not saved to repository.
- This phase adds fail-closed `APP_ENV=production` config validation because no production provider adapter exists. Local dev/test behavior remains mock-backed.
- Not run: automated Playwright E2E, connected-key workspace UI flows, axe/contrast/screen-reader audit, Locust (not installed), repeated/soak load, crash-kill chaos, a real provider, production deployment, Python security/dependency scans, CPU/RSS/connection-pool telemetry, or field Core Web Vitals.

## Phase 9 final local regression

- Backend: `.venv\Scripts\python.exe -m coverage run --source=app,mock_provider -m pytest -q` — **66 passed, 0 failed** in 33.44 seconds. Coverage report: **80% overall** (1,946 statements; 389 not executed). Coverage is line/statement execution, not a reliability or production-readiness score.
- Frontend: `npm test` — **7 passed** across 2 files; `npm run typecheck` and `npm run lint` passed.
- Python checks: `compileall`, `pip check`, Ruff, Pyright and `git diff --check` passed. Pyright reported 0 errors, warnings, or informations; Ruff reported no findings; pip reported no broken requirements.
- The advisory-lock migration runner completed against the verified isolated `invoiceguard_test` database at its current Alembic head. No development or production database URL was supplied to this check.
- YAML syntax/format check passed for `docker-compose.yml`, `render.yaml`, and `.github/workflows/ci.yml` using Prettier. This does not validate Docker image buildability or the Compose runtime schema.
- Docker/container execution remains unavailable because Docker CLI/Desktop is not installed; no container build, compose startup, cloud deployment, or hosted smoke test is claimed. See [DEPLOYMENT_TEST_REPORT.md](DEPLOYMENT_TEST_REPORT.md).

## Phase 10 audit rerun

- Before invoking pytest, a script loaded settings without printing credential values and asserted both `TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL` point to `invoiceguard_test` at `127.0.0.1:55432`.
- `.venv\Scripts\python.exe -m coverage run --source=app,mock_provider -m pytest -q` — **66 passed in 30.58 seconds**. `coverage report -m` again reported **80%** across 1,946 statements, with 389 missed. The integration test `test_invoice_and_job_are_atomic_and_replay_does_not_add_work` exercised create, same-key replay, durable job creation, mock HTTP submission and completed state.
- This is local PostgreSQL + ephemeral loopback mock evidence. No real provider, container, cloud, or public URL was involved.
- Frontend audit rerun: `npm test` — **7 passed** across 2 files; `npm run typecheck`, `npm run lint`, and `npm run build` passed. The build produced JS 412.92 kB (123.23 kB gzip), CSS 66.65 kB (13.71 kB gzip), and index 1.27 kB (0.58 kB gzip).

## Phase 10 validation refresh

- Before running backend tests, settings were parsed without printing credentials. Both `TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL` resolved to host `127.0.0.1`, database `invoiceguard_test`. The test fixture truncates tables in this database, so this check is required before a test run.
- The workspace-local PostgreSQL cluster was stopped initially. To avoid the setup helper's additional role grants in `invoiceguard_dev`, the existing local cluster was started directly with `pg_ctl`; no development migration or development-table operation was run.
- `.venv\Scripts\python.exe -m coverage run --source=app,mock_provider -m pytest -q` — **66 passed, 0 failed in 43.40 seconds**. Coverage was **80%** (1,946 statements; 389 missed). A preceding attempt while PostgreSQL was stopped produced fixture connection errors and was interrupted; it is not counted as a test result.
- `npm --prefix web test` — **7 passed** across 2 files in 3.78 seconds.
- PostgreSQL was stopped afterward, restoring its initial state; a socket check confirmed `127.0.0.1:55432` was closed. No production or development database data was modified by this verification.

## Financial rounding boundary and full regression

- Existing arithmetic used `Decimal.quantize(..., ROUND_HALF_UP)` per line, but no test covered an exact half-cent. Added `test_line_extensions_use_half_up_rounding_before_persistence`: two `0.001 × 5.00` lines each round from `$0.005` to `$0.01`; PostgreSQL stores subtotal/total `$0.02` and both line totals `$0.01`.
- The focused PostgreSQL test passed (**1 passed in 1.04 seconds**). The full isolated backend suite then passed **67 tests in 41.55 seconds** with **80%** statement coverage (1,946 statements; 389 missed). Both test and migration URLs were checked to resolve to loopback `invoiceguard_test` before execution.
- Local PostgreSQL was stopped afterward and port `55432` verified closed. The behavior is now directly tested for the chosen half-up, per-line demo rule; this does not establish jurisdiction-specific tax compliance.

## Deterministic ambiguous-outcome recovery cases

The three explicit ambiguous-result integration scenarios in `tests/test_provider_integration.py` all reach their expected terminal state with the local mock: an after-acceptance timeout is resolved by lookup without a second POST; a before-acceptance timeout is looked up as definitively absent, safely resubmitted, then accepted; and a malformed response is reconciled to acceptance. That is **3/3 tested scenarios reaching their expected terminal state**. It is scenario coverage in deterministic tests, not an empirical production recovery rate or a probability estimate for real provider incidents. Provider consistency and idempotency behavior still require real-provider contract verification.

## CI portability follow-up

The first public GitHub Actions run (`48497214482`, commit `770c5cd`) passed the frontend job and backend lint, type checking, dependency validation, and migrations, but its PostgreSQL suite had **64 passed and 2 failed**. Both failing outage tests replaced the local-only port `55432`; CI PostgreSQL uses port `5432`, so they accidentally connected to a healthy service. A shared test helper now selects an unused loopback port. The affected tests pass locally (**2 passed**), and the full local regression passes (**66 passed in 44.60 seconds**); Ruff and Pyright pass. The corrected commit `28cdeb9` is verified by green GitHub Actions run [48499355306](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48499355306): frontend job passed; backend suite had **66 passed in 19.07 seconds**, and coverage reported **81%** (2,112 statements; 399 missed). The local coverage result remains the separate earlier 80% measurement (1,946 statements; 389 missed).

