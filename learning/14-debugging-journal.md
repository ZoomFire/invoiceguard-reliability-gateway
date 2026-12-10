# Debugging journal

## Phase 1 environment setup

- **Symptom:** Pytest was absent even though dependencies were declared.
- **Cause:** Phase 0 had not installed the optional test extra.
- **Fix:** Installed the project with `python -m pip install -e ".[test]"` inside `.venv`.
- **Prevention:** Keep optional dependency groups explicit and run the documented setup before executing tests.

- **Earlier Phase 0 symptom:** SQLAlchemy's compiled Cython extension import was blocked by Windows application control.
- **Cause:** Host policy rejected a compiled extension DLL.
- **Fix:** Built SQLAlchemy as a pure-Python wheel using its documented `DISABLE_SQLALCHEMY_CEXT` install option scoped to the local command. No global Windows policy changed.
- **Prevention:** Verify imports in the target environment; use the supported pure-Python build in restricted environments.

## Phase 1 application findings

- **First test run:** passed, but showed a Starlette deprecation warning for `HTTP_422_UNPROCESSABLE_ENTITY` and pytest-asyncio's event-loop-policy warning. The app uses current `HTTP_422_UNPROCESSABLE_CONTENT`; pytest-asyncio was unnecessary because these tests are synchronous, so it was removed from the test extra. Final suite passed without warnings.
- **Malformed JSON behavior:** this API's custom `RequestValidationError` handler intentionally maps body parse errors to the same standardized 422 envelope as schema failures. The general REST lesson documents that fact instead of claiming this app returns 400 for malformed JSON.
- **Live verification:** Uvicorn started on 127.0.0.1:8000. Valid invoice POST returned 201; retrieve/list returned 200; missing ID returned 404; missing buyer, negative quantity, and mismatched total returned 422; Swagger UI returned 200. The access logs included request IDs and actual response statuses.
- **Storage limitation:** the server process was stopped after the demo. Its in-memory invoice data is lost; no durability claim is made.

## Phase 2 database findings

- **SQLAlchemy DLL was blocked again:** pip selected the compiled wheel even though `DISABLE_SQLALCHEMY_CEXT=1` was set. The environment variable controls a source build, so that setting alone did not prevent a binary wheel. Reinstalled using `--no-binary=sqlalchemy`; SQLAlchemy imports then succeeded without changing Windows security.
- **Psycopg binary DLL was blocked:** Psycopg binary implementation could not load under host application control. Switched the database extra to Psycopg's Python implementation. Its first import then reported `libpq library not found`; the EDB PostgreSQL bundle contains `libpq.dll`. `app/db/driver.py` adds its bin directory to this Python process's PATH and DLL search path before opening an engine. No machine-wide PATH or policy was changed.
- **Bootstrap SQL printed credentials:** the first setup run displayed generated role passwords in psql's returned `format(...)` rows. Treated them as exposed, immediately rotated the postgres/owner/app passwords, updated ignored `.env`, and changed the setup script to redirect credential-bearing query output to the Windows `NUL` device. No credential was committed or sent to an external service. The reusable script now emits no passwords.
- **First Pyright run used the wrong interpreter:** it reported FastAPI/SQLAlchemy imports missing because the npm Pyright process did not discover `.venv`. Added `venvPath` and `venv` in `pyproject.toml`; standard-mode Pyright then found one true return annotation mismatch in `/ready`. Changed that handler to return JSONResponse in both cases. Final Pyright result: 0 errors, 0 warnings.
- **Test isolation:** existing Phase 1 tests would have continued to use process memory. Moved the fixture to `tests/conftest.py`, where each test uses the dedicated PostgreSQL test database and cleans only test invoice tables using the owner role. All API regressions then passed against actual PostgreSQL.
- **Observed results:** the transaction failure left 0 matching invoice rows before and after; the simultaneous duplicate race produced 1 HTTP 201, 11 HTTP 409, and one row; test schema downgrade/re-upgrade succeeded; the query-plan script rolled back 10,000 synthetic headers.

## Phase 3 idempotency findings

- **pytest log capture disappeared:** an initial `caplog` assertion could not find the route event because `create_app()` configures logging by clearing root handlers, including pytest's capture handler. The captured stderr JSON showed the expected event and replay fields and omitted the raw key. Updated the test to patch/capture the route logger call directly; no application behavior needed changing.
- **Unsafe check-then-insert reproduction:** two independent transactions synchronized after their SELECT. Both observed zero, then both inserted because the disposable lab table intentionally had no unique constraint. Production code uses PostgreSQL `ON CONFLICT` and a composite unique constraint instead.
- **Same-key concurrency:** requests through independent Sessions initially all completed with HTTP 201; database inspection proved one invoice/one claim. A later two-process run confirmed the constraint works across separate Uvicorn processes.
- **Actual high-concurrency run:** one invoice was persisted for each sequential 10, concurrent 10, 50, and 100 request batch. Each batch had one initial response and the rest replayed; no unexpected statuses occurred. Measurements are local smoke data, not capacity guarantees.

## Phase 5 queue and worker findings

- **First worker test run:** the worker path exposed a missing UUID import before any provider request. Added the import and reran the full loopback worker suite.
- **ORM response serialization:** SQLAlchemy UUID fields did not validate as API `str` fields through `from_attributes`. The submission response now explicitly maps UUIDs to strings at the route boundary.
- **Lease recovery transaction:** tests showed the recovery transition was persisted as pending but was not selected in the same transaction during the synthetic-time test. Split recovery and claim into two short committed transactions. Concurrent workers remain safe because expired rows are locked with `SKIP LOCKED` and eligible claiming is independently locked.
- **Atomic enqueue proof:** a controlled `_new_processing_job` failure raises inside the invoice transaction; PostgreSQL leaves no matching invoice, submission, or idempotency record. The rollback integration test passed.
- **Live process observation:** a separate `python -m app.worker` process consumed a queued invoice. A second after-accept-timeout run made one provider record and two calls (POST + lookup), then accepted locally. This was the independent mock only.
- **Bounded worker measurement:** the first benchmark attempt observed a local connection reset while the API was reloading. The helper now retries transport errors with the exact same idempotency key/body. The rerun completed two batches of ten; one worker measured 5.13 jobs/s and two measured 3.60 jobs/s. The small sample includes process startup and is not a capacity claim.
# Phase 6 — debugging journal

## Test-schema rebuild found a historical downgrade defect

Running the test-only rebuild script first failed while downgrading revision 06: rollback recreated `ck_provider_submissions_status` without the valid `queued` state, while existing test rows had that status. PostgreSQL rejected the constraint and transactional DDL rolled back; no test table was dropped. I corrected the downgrade to preserve `queued` and reran the script successfully on the isolated test DB. This keeps rollback valid without rewriting status data.

## Auth dependency test setup

Adding auth initially caused old tests to return 401, as expected because they had no key. Tests now issue synthetic API keys in fixtures. A route-scope test first returned 503 because injected repository apps did not construct a job repository; composition root now derives its engine/session from the supplied repository so normal dependency wiring still works.

## HMAC raw-byte test

Webhook tests exercise valid HMAC, changed signed content, old timestamp, duplicate delivery and stale revision behavior. Synthetic secret only; never use a real provider key in tests.

## Phase 7 — Vite blocked by local Application Control

`npm run typecheck` and `npm run lint` work, but Vite build and dev startup both stop while loading `@rollup/rollup-win32-x64-msvc` with `ERR_DLOPEN_FAILED`. Windows Application Control names the native module as blocked. I stopped at the policy boundary rather than trying to replace/disable the control. Result: source checks are verified; actual rendering, screenshots and browser flows remain unverified.

## Phase 8 — supported WASM bundler and live browser

The native Rollup package was blocked by the host. `@rollup/wasm-node` is Rollup's platform-independent Node build. Installing it alone did not alter Vite's `rollup` resolution; declaring the npm alias in the frontend dev dependencies made Vite dedupe to the WASM build. `npm run dev` and `npm run build` then succeeded without changing Windows security policy. npm audit reported zero advisories at installation/check time.

The first FastAPI startup after `web/dist` appeared failed during route construction: FastAPI attempted to turn `FileResponse | JSONResponse` into a Pydantic response model. Annotating the SPA handler with the common `Response` base class fixed schema generation; the app then started on free port 8001 and returned 200 for `/` and `/docs`. Port 8000 was already occupied, so verification used a separate port and did not stop that process.

At 360 CSS px, the first of 160 route/viewport checks found horizontal overflow. Bounding boxes showed `.nav-inner` had an inherited 18px flex gap while the brand and action group nearly filled its available width. Removing that gap only below the existing 560px breakpoint resolved the overflow; a repeat of all 160 combinations showed none.

## Phase 8 — controlled benchmark cleanup order

The first API benchmark ran its HTTP cases, then the cleanup transaction violated a `RESTRICT` FK: processing jobs reference provider-submission rows. PostgreSQL rolled the transaction back, leaving only the run's synthetic rows in `invoiceguard_test`. I queried the unique `P8-<run-id>` references, deleted dependent audit/jobs before provider submissions/items/idempotency/invoice rows, removed the six temporary API keys by their test-run window, verified no synthetic rows remained, then fixed cleanup dependency order in `scripts/benchmark_api.py` and reran successfully. The successful run verified cleanup again.

## Phase 8 — production configuration finding

Settings default to local mock mode and there is no production adapter. Allowing `APP_ENV=production` would make a deployed API appear configured while no supported worker can deliver provider jobs. Added a Pydantic model validator that rejects production mode until a production provider and worker mode exist, plus parameterized fail-closed tests. Development/test defaults remain unchanged.

## Phase 9 — deployment configuration boundaries

No Dockerfile, Compose topology, CI workflow or Git remote was present; Docker Desktop is not installed in the available host. Prepared artifacts are therefore source-reviewed, not image/cloud verified. Render internal hostnames are generated; Blueprint references exact `hostport` values, and the entrypoint adds the scheme before process startup. The mock webhook allowlist accepts loopback only in dev/test and one explicitly configured service host in portfolio mode. Production remains rejected.
