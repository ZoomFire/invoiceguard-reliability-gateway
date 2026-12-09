# InvoiceGuard

InvoiceGuard is an independent portfolio project: an e-invoicing reliability and recovery gateway for systems that submit invoices to external providers. The initial provider is a local mock; this is not an official Marmin product and does not claim to describe Marmin's API.

## Current phase

Phase 7: backend reliability, scoped API keys and signed mock webhooks are implemented; a React/TypeScript product site and authenticated workspace now sit on top of the existing API. Frontend sources type-check and lint, but Windows Application Control blocks Rollup before Vite can serve or bundle the site, so browser rendering is not verified. No live Marmin calls or compliance claims. See [the Phase 7 requirements](docs/phases/PHASE_07_REQUIREMENTS.md), [frontend architecture](docs/FRONTEND_ARCHITECTURE.md), [API contracts](docs/API.md), and [learning notes](learning/09-frontend-engineering.md).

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

Frontend source is under `web/`. Run `npm --prefix web install` and `npm --prefix web run dev` with the API listening on port 8000. `npm --prefix web run typecheck` and `npm --prefix web run lint` check the frontend. On the current Windows host, Application Control blocks Rollup's native module, so Vite cannot start until that host policy permits the installed dependency; no bypass was attempted. If the build is available in another approved environment, `npm --prefix web run build` creates `web/dist`, which FastAPI can serve on the same origin.

No database credentials or provider secrets belong in Git. `.env` is ignored; `.env.example` contains placeholders only.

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

The API uses PostgreSQL and Alembic migrations through revision 07. The durable queue, local mock worker, API-key scopes, signed webhook inbox, and React frontend source are implemented. The frontend production build and visual browser verification remain unverified on this host due to an operating-system policy blocking Rollup's native module. Containers, production deployment, and a verified live provider adapter remain future work. Local idempotency and reconciliation reduce duplicate risk but cannot guarantee exactly-once effects with an arbitrary external provider.
