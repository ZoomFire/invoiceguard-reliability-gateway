# InvoiceGuard

InvoiceGuard is an independent portfolio project: an e-invoicing reliability and recovery gateway for systems that submit invoices to external providers. The initial provider is a local mock; this is not an official Marmin product and does not claim to describe Marmin's API.

## Current phase

Phase 10: implementation phases are being audited and converted into an interactive learning curriculum. The source-backed [capability matrix](docs/PROJECT_CAPABILITY_MATRIX.md) separates verified local/CI behavior from unexecuted deployment configuration. GitHub Actions run [48513041921](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48513041921) succeeded on source commit `f753e08`, including backend and frontend jobs. Docker has not been built, no cloud resource or deployed URL exists, and the provider remains a local mock. Start at the [interview guide](interview/README.md), [architecture atlas](docs/PHASE_10_ARCHITECTURE_ATLAS.md), and [Phase 10 requirements](docs/phases/PHASE_10_REQUIREMENTS.md); prior deployment evidence remains in [Phase 9 report](docs/DEPLOYMENT_TEST_REPORT.md).

## Development setup

Requirements: Python 3.11–3.15. The local setup uses a workspace-local PostgreSQL cluster; Docker is not required. PostgreSQL binaries and data remain in ignored `.local/`, and generated credentials remain in ignored `.env`.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[database,test,provider]"
./scripts/setup_local_postgres.ps1
./scripts/migrate.ps1 -Database development
./scripts/migrate.ps1 -Database test
python -m pytest -q
./scripts/start_api.ps1
```

To run the local idempotency/concurrency lab against the API and dev database:

```powershell
python scripts/demo_unsafe_race.py
python scripts/demo_idempotency.py
```

Stop the local PostgreSQL process with `./scripts/stop_local_postgres.ps1`. Start the provider simulator separately with `python -m uvicorn mock_provider.main:app --host 127.0.0.1 --port 8010`. Set `PROVIDER_MODE=mock` in API and worker processes. Start the API and worker in separate terminals with `./scripts/start_api.ps1` and `python -m app.worker`. The API accepts durable work; only the worker calls the provider. See [the worker lab](docs/WORKER_ARCHITECTURE.md#local-lab).

Frontend source is under `web/`. In PowerShell, from the repository root, install the locked dependencies and start Vite with the API listening on port 8000:

```powershell
npm --prefix web ci
npm --prefix web run dev
```

Alternatively, from `web/`, use `npm ci` then `npm run dev`. The lockfile maps Rollup to its supported WASM distribution because Windows Application Control blocks the native module used by stale or non-lockfile installs. If the error still names `@rollup/rollup-win32-x64-msvc`, stop Vite and reinstall with `npm --prefix web ci` so `node_modules` matches the lockfile; do not change the host application-control policy. Frontend checks are `npm --prefix web test`, `typecheck`, `lint`, and `build`. Vite serves the app locally; a production build creates `web/dist`, which FastAPI can serve on the same origin.

The API launcher `./scripts/start_api.ps1` uses `.venv\Scripts\python.exe -m uvicorn`, avoiding the standalone `uvicorn.exe` launcher that some Windows Application Control policies block. If invoking the script is blocked, run the same module command directly from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The Python interpreter itself must be permitted by the host policy.

No database credentials or provider secrets belong in Git. `.env` is ignored; `.env.example` contains placeholders only.

## Docker and Compose (prepared, awaiting Docker Desktop validation)

Install Docker Desktop with Linux containers, then create a separate local Compose environment. The example file uses isolated synthetic local credentials; do not reuse them in a cloud service.

```powershell
Copy-Item .env.docker.example .env.docker
# Replace the two placeholder secrets in .env.docker with random local values.
docker compose --env-file .env.docker config
docker compose --env-file .env.docker up --build -d
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/ready
```

Compose retains PostgreSQL and mock-provider data in named volumes. Stop it with `docker compose --env-file .env.docker down`; do not add `-v` unless intentionally deleting that local state. See [operations runbook](docs/OPERATIONS_RUNBOOK.md). Docker Desktop is not installed in the current verification environment, so these commands and image sizes are not claimed as verified.

GitHub Actions quality checks are defined in [.github/workflows/ci.yml](.github/workflows/ci.yml). The first public run exposed two backend test assumptions about PostgreSQL port 55432; tests now use an unused loopback port. Run [48513041921](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48513041921) passed both jobs on source commit `f753e08`: 67 backend tests passed in 16.96 seconds with 81% statement coverage; frontend checks and build passed. Render is the documented paid portfolio target; no infrastructure is provisioned. The workspace is intentionally key-gated and there is no visitor-shared demo credential.

## Architecture direction

A modular monolith exposes a FastAPI REST API. PostgreSQL stores invoices, durable jobs, provider submissions, heartbeats, audit events, API-key metadata, and normalized mock webhook inbox records. A separate worker process claims and processes jobs/events. `web/` contains a React/TypeScript public product site and operator workspace. The provider adapter is a deterministic local mock.

## Current API

- `GET /health`, `GET /ready`, `GET /api/v1`
- `POST /api/v1/invoices`, `GET /api/v1/invoices`, `GET /api/v1/invoices/{invoice_id}`
- `POST /api/v1/invoices/{invoice_id}/provider-submissions`, `GET /api/v1/provider-submissions/{submission_id}` (durable queue acknowledgement and database-only status)
- `GET /api/v1/jobs`, `/api/v1/jobs/failed`, `/api/v1/jobs/{job_id}`, invoice audit events, `/api/v1/metrics`, `/api/v1/workers/health`
- Swagger UI: `/docs`; OpenAPI document: `/openapi.json`

Invoices, line items, idempotency results, jobs, and audit events persist in PostgreSQL. Invoice creation atomically queues work with `Idempotency-Key`; see [docs/API.md](docs/API.md). Totals use an explicitly documented demo calculation and do not claim tax or e-invoicing regulatory compliance.

## Project status

The API uses PostgreSQL and Alembic migrations through revision 07. The local regression passed 67 backend tests and 7 frontend tests, with 80% backend statement coverage; CI run [48513041921](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48513041921) passed 67 backend tests in 16.96 seconds and measured 81% coverage on its separate source denominator. The isolated 100-request same-key benchmark preserved one invoice/job/idempotency claim. See the [test report](docs/TEST_REPORT.md) for evidence and limitations. Phase 9 container/CI/Render configuration is published, but Docker has not been built and cloud resources have not been provisioned. No cloud URL or deployment success is claimed. `APP_ENV=production` intentionally fails closed because there is no real provider adapter or production worker policy. Local idempotency cannot guarantee exactly-once external effects.

Phase 10 audit: the local regression against isolated `invoiceguard_test` passed 67 backend tests in 41.55 seconds; coverage measured 80% (1,946 statements; 389 missed). GitHub Actions run [48513041921](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48513041921) passed backend and frontend jobs. Seven frontend tests passed in the recorded local regression and CI. The isolated 100-request same-key benchmark is a bounded local measurement, not production capacity. Start learning at [interview/](interview/README.md) and review the [capability matrix](docs/PROJECT_CAPABILITY_MATRIX.md).
