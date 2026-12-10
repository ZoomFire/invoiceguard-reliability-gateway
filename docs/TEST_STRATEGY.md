# Testing strategy

## Testing pyramid for InvoiceGuard

Prefer many fast unit tests for pure rules, fewer PostgreSQL integration tests for database guarantees, a focused set of real loopback HTTP/provider tests, and a smaller number of browser journeys. A broad suite is useful only when assertions cover meaningful behavior and fixtures isolate side effects.

| Layer | What it proves here | Example |
|---|---|---|
| Unit | Pure calculations and decision rules | Decimal validation, retry delay, HMAC helpers |
| PostgreSQL integration | Real schema, constraints, transactions, locking | Unique claims, rollback, `SKIP LOCKED`, tenant isolation |
| Provider/HTTP integration | Serialization and transport across a loopback socket | API worker talking to independent mock provider |
| Frontend component | User-visible UI behavior in jsdom | Nav, theme, access gate, API-client errors |
| Browser/E2E | Rendered routes, viewport and actual user flow | Local browser smoke and responsive sweep; not yet automated Playwright |

## Backend practices

- `pytest` discovers `test_*.py` and `Test*` classes. Assertions compare observed response/state against expected invariants.
- `tests/conftest.py` requires explicit `TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL`, truncates only `invoiceguard_test`, and disposes both pools. Tests must not silently fall back to `DATABASE_URL`.
- Use real PostgreSQL for PostgreSQL semantics: `NUMERIC`, JSONB, `ON CONFLICT`, `SKIP LOCKED`, named constraints and concurrent transactions. SQLite is used only inside the independent mock provider test service, not as a substitute for InvoiceGuard's database locking tests.
- Fixtures are per-test unless a measured setup cost justifies broader scope. Per-test cleanup keeps results repeatable and prevents state leakage.
- Use `TestClient` for in-process ASGI integration and loopback Uvicorn plus HTTPX where real socket/provider boundaries matter.
- Use parameterized tests for equivalence classes and boundaries; use fakes for deterministic unit paths, but retain actual HTTP tests for provider protocol evidence.
- Coverage measures executed lines/branches, not quality, race safety, or requirement completeness.

## Frontend practices

Vitest and React Testing Library cover user-visible behavior without binding tests to component internals. Current automated frontend tests cover API headers/errors/no retries, synthetic exact-cent arithmetic, public navigation, Escape dismissal, theme names/state, and protected workspace gating. The real browser sweep is manual/interactive QA, not Playwright automation. Extend tests around API-backed forms and loading/error states before claiming complete UI E2E coverage.

## Reproduction

```powershell
cd D:\InvoiceGuard
\.venv\Scripts\Activate.ps1
python -m pytest --collect-only -q
python -m coverage run --source=app,mock_provider -m pytest -q
python -m coverage report -m
python -m compileall -q app mock_provider tests scripts alembic
.\scripts\migrate.ps1 -Database test
```

```powershell
cd D:\InvoiceGuard\web
npm ci
npm test
npm run typecheck
npm run lint
npm run build
npm audit --audit-level=low
```

Run `python scripts/benchmark_api.py` from the repo root only after the test database is migrated. The script has a hard loopback/`*_test` database guard, starts its own ephemeral HTTP listener, uses synthetic rows, verifies durable row counts, and cleans up its generated records in `finally`.
