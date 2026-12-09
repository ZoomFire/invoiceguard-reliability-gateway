# Test and verification report — Phase 2

## Automated tests

Command: `python -m pytest -q`

Observed: **19 passed** against PostgreSQL 18.7. Test setup targets only `invoiceguard_test`, truncates only its invoice tables before each test, and disposes both runtime and owner connection pools afterward.

Coverage includes API health/readiness/version, invoice create/retrieve/missing, schema and money validation, duplicate reference, pagination, database migration version/tables, Numeric precision, persisted invoice-item relation, database unique constraint, multi-row rollback, and database-down readiness.

## Type checking

Command: `npx --yes pyright`

Observed: **0 errors, 0 warnings, 0 informations** in standard mode, using `.venv` as configured in `pyproject.toml`. Workspace Pylance configuration remains `python.analysis.typeCheckingMode: standard`.

## Live API and persistence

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

`python -m compileall -q app tests scripts` and `git diff --check` are also run before commit.
