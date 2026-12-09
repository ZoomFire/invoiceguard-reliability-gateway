# InvoiceGuard

InvoiceGuard is an independent portfolio project: an e-invoicing reliability and recovery gateway for systems that submit invoices to external providers. The initial provider is a local mock; this is not an official Marmin product and does not claim to describe Marmin's API.

## Current phase

Phase 3: PostgreSQL-backed invoice creation with request idempotency and concurrency-safe duplicate prevention. See [learning/05-concurrency-and-idempotency.md](learning/05-concurrency-and-idempotency.md), [docs/RELIABILITY.md](docs/RELIABILITY.md), and [learning/16-learning-progress.md](learning/16-learning-progress.md).

## Development setup

Requirements: Python 3.11–3.15. The local setup uses a workspace-local PostgreSQL cluster; Docker is not required. PostgreSQL binaries and data remain in ignored `.local/`, and generated credentials remain in ignored `.env`.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[database,test]"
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

Stop the local PostgreSQL process with `./scripts/stop_local_postgres.ps1`. Provider HTTPX and Locust load-testing tools have separate extras.

No database credentials or provider secrets belong in Git. `.env` is ignored; `.env.example` contains placeholders only.

## Planned architecture

A modular monolith exposes a FastAPI REST API. PostgreSQL stores invoices, durable jobs, provider events, webhook events, and audit records. A separate worker process claims and processes jobs. A React/TypeScript dashboard displays persisted operational state. The provider adapter starts as a deterministic mock.

## Current API

- `GET /health`, `GET /ready`, `GET /api/v1`
- `POST /api/v1/invoices`, `GET /api/v1/invoices`, `GET /api/v1/invoices/{invoice_id}`
- Swagger UI: `/docs`; OpenAPI document: `/openapi.json`

Invoices, line items, and idempotency results persist in PostgreSQL. Invoice creation requires `Idempotency-Key`; see [docs/API.md](docs/API.md). Totals use an explicitly documented demo calculation and do not claim tax or e-invoicing regulatory compliance.

## Project status

The API uses PostgreSQL and Alembic migrations. Durable jobs, provider integration, authentication, frontend, containers, and deployment remain future work. Local request idempotency does not guarantee exactly-once work at a future external provider.
