# Phase 8 baseline report

## Scope and source of truth

Repository review covered `README.md`, `docs/`, `learning/`, backend application and repository layers, Alembic revisions 01–07, provider simulator, API-key and webhook code, worker/reconciliation logic, React routes, and existing tests. Phase 0–7 implementation is represented by the code and commit history; historical measurements in `docs/TEST_REPORT.md` remain historical observations.

At the start of Phase 8, the worktree already contained user-session changes in `app/main.py`, `web/package.json`, and `web/package-lock.json`, plus an untracked `.vscode/` directory. These were retained and reviewed; `.vscode/` was not read or modified. Phase 7's native Rollup failure had already been addressed with the Rollup WASM package, although the README still described the old failure.

## Environment

- Windows 11 Home, build 26300; visible memory 16,168,384 KiB (approximately 15.4 GiB).
- Python 3.15.2 in `.venv`; Node.js 26.14.0; npm 11.21.3.
- PostgreSQL 18.7 local cluster, loopback port 55432.
- API test requests used only `invoiceguard_test`; the benchmark script independently refuses non-loopback databases without a distinct `*_test` database name.
- No real provider, public endpoint, production database, or customer record was used.

## Initial quality status

| Area | Baseline observation |
|---|---|
| Backend tests | Existing suite had 59 collected tests; initial Phase 8 rerun: 59 passed in 41.03 s against PostgreSQL test DB. |
| Backend coverage | Coverage.py available. Initial run: 80% overall (1,930 statements); worker 58%, provider-submission module 25%. Coverage is execution, not behavioral proof. |
| Frontend tests | No component-test runner or E2E test suite existed. |
| Typecheck / lint / build | `npm run typecheck`, `npm run lint`, and production `npm run build` passed after replacing the blocked native Rollup binding with `@rollup/wasm-node`. |
| Backend startup | `python -m uvicorn` starts the built app. Port 8000 was already occupied; a temporary verification server on port 8001 returned 200 for `/` and `/docs`. |
| Database migration | Development and test databases were observed at Alembic head `20261209_07`; migrations were applied to the test DB before tests. |
| Browser | The app rendered in a local browser. Initial 360px sweep found 1–2px horizontal overflow from inherited flex gap in the mobile header. |
| Accessibility | Existing source had semantic landmarks, labels, status text, focus styles and reduced-motion handling. No axe scan, contrast calculation or screen-reader audit existed. |
| Security | API key scopes, tenant predicates, bounded body sizes and signed mock webhooks exist. No live adapter, production secrets service, CSP, penetration test or Python dependency scan was verified. |

## First measured loopback API baseline

`python scripts/benchmark_api.py` sends real HTTP to a temporary Uvicorn socket while its process is bound to the isolated PostgreSQL test database. This is a small local benchmark, not a capacity claim.

| Workload | Requests | Mean | p50 | p95 | p99 | Throughput | Result |
|---|---:|---:|---:|---:|---:|---:|---|
| `GET /health` | 30 | 3.66 ms | 2.57 ms | 3.45 ms | 38.67 ms | 273.15 req/s | 30/30 HTTP 200 |
| Authenticated paginated invoice list | 30 | 13.11 ms | 10.91 ms | 14.38 ms | 75.12 ms | 76.27 req/s | 30/30 HTTP 200 |
| Same-key invoice POST, concurrency 1 | 1 | 50.55 ms | 50.55 ms | 50.55 ms | 50.55 ms | 19.78 req/s | 1 invoice, 1 job, 1 key claim |
| Same-key POST, concurrency 10 | 10 | 307.55 ms | 299.65 ms | 324.00 ms | 324.00 ms | 30.39 req/s | 1 invoice/job/claim, 9 replays |
| Same-key POST, concurrency 25 | 25 | 320.88 ms | 340.31 ms | 372.25 ms | 373.93 ms | 63.01 req/s | 1 invoice/job/claim, 24 replays |
| Same-key POST, concurrency 50 | 50 | 480.27 ms | 488.98 ms | 613.51 ms | 619.36 ms | 69.50 req/s | 1 invoice/job/claim, 49 replays |
| Same-key POST, concurrency 100 | 100 | 799.41 ms | 801.60 ms | 1,184.93 ms | 1,187.59 ms | 70.42 req/s | 1 invoice/job/claim, 99 replays |

Each concurrent case returned HTTP 201 for every request. The script queried PostgreSQL for each expected invoice, queue job, and idempotency claim, then removed only its run-specific rows and temporary API keys. A post-run query confirmed zero remaining `P8-` invoices and `p8-` idempotency rows. The 30-request p99 values are especially noisy; no CPU/RSS, sustained queue, soak, or high-volume throughput claim is made.

## Browser and responsive baseline

The real Vite-rendered site was inspected in a local browser. Twenty public and workspace routes were loaded at 360, 390, 430, 768, 1024, 1280, 1440, and 1920 CSS px (160 route/viewport checks). After the measured mobile header fix, all 160 had no document-level horizontal overflow. The workspace remained protected by its no-key gate. Browser console returned no warnings or errors. A homepage screenshot was visually inspected in the browser tool but not saved as a repository image.

## Not measured at baseline

No real provider endpoint exists; no production traffic or realistic customer dataset exists; no sustained Locust test, field Core Web Vitals, Lighthouse score, accessibility certification, multi-host behavior, or production CPU/memory sample was available. These are unknown, not zero.
