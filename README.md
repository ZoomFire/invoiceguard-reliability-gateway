# InvoiceGuard

InvoiceGuard is an independent portfolio project: an e-invoicing reliability and recovery gateway for systems that submit invoices to external providers. The initial provider is a local mock; this is not an official Marmin product and does not claim to describe Marmin's API.

## Current phase

Phase 1: FastAPI backend and REST API. See [learning/00-learning-roadmap.md](learning/00-learning-roadmap.md), [learning/02-python-backend.md](learning/02-python-backend.md), [learning/03-rest-api.md](learning/03-rest-api.md), and [learning/16-learning-progress.md](learning/16-learning-progress.md).

## Development setup

Requirements: Python 3.11–3.15. PostgreSQL and Docker are not needed for the initial Phase 0 foundation; they will be needed for the planned durable queue and database work.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

When database work begins, install its optional stack with `python -m pip install -e ".[database,test]"`. Provider HTTPX and Locust load-testing tools have separate extras so they need not be installed before their phases.

No database credentials or provider secrets belong in Git. `.env` is ignored; `.env.example` contains placeholders only.

## Planned architecture

A modular monolith exposes a FastAPI REST API. PostgreSQL stores invoices, durable jobs, provider events, webhook events, and audit records. A separate worker process claims and processes jobs. A React/TypeScript dashboard displays persisted operational state. The provider adapter starts as a deterministic mock.

## Current API (Phase 1)

- `GET /health`, `GET /ready`, `GET /api/v1`
- `POST /api/v1/invoices`, `GET /api/v1/invoices`, `GET /api/v1/invoices/{invoice_id}`
- Swagger UI: `/docs`; OpenAPI document: `/openapi.json`

Invoice records currently live only in process memory. Restarting the API clears them. Totals use an explicitly documented demo calculation and do not claim tax or e-invoicing regulatory compliance.

## Project status

The Phase 1 API is implemented with a temporary repository. PostgreSQL, durable jobs, provider integration, authentication, frontend, containers, tests beyond the current API suite, and deployment remain future work.
