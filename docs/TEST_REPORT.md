# Test and verification report

## Automated tests

Command: `\.venv\Scripts\python.exe -m pytest -q`

Phase 2 baseline: **19 passed** against PostgreSQL 18.7. Phase 3 final suite: **32 passed**. Tests target only `invoiceguard_test`; fixtures truncate only `idempotency_records`, `invoice_items`, and `invoices` in that dedicated database, then dispose runtime and owner pools.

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
