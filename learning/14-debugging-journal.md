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
