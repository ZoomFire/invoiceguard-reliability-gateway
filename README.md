# InvoiceGuard

InvoiceGuard is an independent portfolio project: an e-invoicing reliability and recovery gateway for systems that submit invoices to external providers. The initial provider is a local mock; this is not an official Marmin product and does not claim to describe Marmin's API.

## Current phase

Phase 5: PostgreSQL-backed invoice creation, a durable jobs queue, and a separate worker that submits to an independent loopback mock HTTP service. Ambiguous provider outcomes are reconciled by stable reference. This does not make live Marmin calls or claim regulatory compliance. See [docs/WORKER_ARCHITECTURE.md](docs/WORKER_ARCHITECTURE.md), [docs/API.md](docs/API.md), and [learning/07-distributed-systems.md](learning/07-distributed-systems.md).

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

No database credentials or provider secrets belong in Git. `.env` is ignored; `.env.example` contains placeholders only.

## Architecture direction

A modular monolith exposes a FastAPI REST API. PostgreSQL stores invoices, durable jobs, provider submissions, heartbeats, and audit events. A separate worker process claims and processes jobs. A React/TypeScript dashboard is future work. The provider adapter is a deterministic local mock.

## Current API

- `GET /health`, `GET /ready`, `GET /api/v1`
- `POST /api/v1/invoices`, `GET /api/v1/invoices`, `GET /api/v1/invoices/{invoice_id}`
- `POST /api/v1/invoices/{invoice_id}/provider-submissions`, `GET /api/v1/provider-submissions/{submission_id}` (durable queue acknowledgement and database-only status)
- `GET /api/v1/jobs`, `/api/v1/jobs/failed`, `/api/v1/jobs/{job_id}`, invoice audit events, `/api/v1/metrics`, `/api/v1/workers/health`
- Swagger UI: `/docs`; OpenAPI document: `/openapi.json`

Invoices, line items, idempotency results, jobs, and audit events persist in PostgreSQL. Invoice creation atomically queues work with `Idempotency-Key`; see [docs/API.md](docs/API.md). Totals use an explicitly documented demo calculation and do not claim tax or e-invoicing regulatory compliance.

## Project status

The API uses PostgreSQL and Alembic migrations. The durable queue and local mock worker are implemented. Webhooks, authentication, frontend, containers, production deployment, and a verified live provider adapter remain future work. Local idempotency and reconciliation reduce duplicate risk but cannot guarantee exactly-once effects with an arbitrary external provider.
