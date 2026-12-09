# InvoiceGuard

InvoiceGuard is an independent portfolio project: an e-invoicing reliability and recovery gateway for systems that submit invoices to external providers. The initial provider is a local mock; this is not an official Marmin product and does not claim to describe Marmin's API.

## Current phase

Phase 0: environment and engineering foundations. See [learning/00-learning-roadmap.md](learning/00-learning-roadmap.md) and [learning/16-learning-progress.md](learning/16-learning-progress.md).

## Development setup

Requirements: Python 3.11–3.15. PostgreSQL and Docker are not needed for the initial Phase 0 foundation; they will be needed for the planned durable queue and database work.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
Copy-Item .env.example .env
```

No database credentials or provider secrets belong in Git. `.env` is ignored; `.env.example` contains placeholders only.

## Planned architecture

A modular monolith exposes a FastAPI REST API. PostgreSQL stores invoices, durable jobs, provider events, webhook events, and audit records. A separate worker process claims and processes jobs. A React/TypeScript dashboard displays persisted operational state. The provider adapter starts as a deterministic mock.

## Project status

The current repository contains the learning roadmap and Python project metadata only. API, database, worker, frontend, tests, containers, and deployment have not yet been implemented.
