# Lesson — FastAPI, REST and the HTTP request path

This is a source-grounded study lesson. Reading it does not mark the learner as having mastered FastAPI; the exercise at the end is for active recall.

## 1. What is it?

**Hinglish:** REST ek style hai jahan client resources ko HTTP methods aur URLs se read ya change karta hai. FastAPI Python framework hai jo HTTP request ko typed Python function se jodta hai, input validate karta hai, response serialize karta hai, aur OpenAPI documentation generate karta hai. Uvicorn ASGI server hai; woh network par HTTP receive karke ASGI app ko call karta hai.

InvoiceGuard ka resource invoice hai. Isliye client `POST /api/v1/invoices` se create karta hai, `GET /api/v1/invoices/{invoice_id}` se status/resource read karta hai.

## 2. Why does it exist?

ERP ko ek stable, documented contract chahiye: kaunsa URL call karna hai, kaunse headers dene hain, body ka format kya hai, aur har result ka HTTP status kya hoga. Framework ke bina request parsing, validation errors, serialization, docs aur routing ka bahut plumbing humein khud maintain karna padta.

## 3. Real problem and analogy

**Hinglish:** FastAPI ko reception desk samjho. Request mein form/body, identity header aur requested kaam aata hai. Reception format check karta hai, caller ka access check hota hai, phir sahi department/service ko request di jaati hai. Lekin reception ka “form receive ho gaya” provider ka “invoice accept ho gaya” nahi hota.

REST naming analogy: `/invoices` collection hai; `POST` naya resource banata hai, `GET` representation padhta hai. HTTP method/status contract client ko behavior samjhate hain.

## 4. Actual InvoiceGuard request: inputs → outputs

`POST /api/v1/invoices` route [`create_invoice`](../app/api/v1.py#L219) leta hai:

- JSON `payload: InvoiceCreate` — typed invoice body.
- `Idempotency-Key` header — required, length/pattern bounded.
- Optional `X-Mock-Scenario` header — only allowed in local/test mock mode.
- `Request`, `Response`, service dependency, and `Principal` dependency.

Route service ko payload, idempotency key, request correlation ID, mock scenario, retry limit aur authenticated tenant ID deta hai. Service/repository successful create ya replay ka invoice record return karte hain. Route response par `Idempotency-Replayed` header set karke `InvoiceRead` return karta hai; FastAPI response model se output shape serialize karta hai. OpenAPI operation declares HTTP `201` for a new invoice and a replay of the successful create result.

## 5. How request handling works internally

1. Uvicorn accepts HTTP and invokes the ASGI application.
2. App middleware bounds body size and manages request correlation/access logging. [`RequestContextMiddleware`](../app/core/middleware.py) accepts a valid UUID `X-Request-ID` or generates one and returns it in the response header.
3. FastAPI matches the method/path against the router included by [`create_app`](../app/main.py#L38).
4. FastAPI parses/validates the body, headers, query parameters, and declared dependencies using route annotations and Pydantic models.
5. `require_scope("invoices:write")` resolves the API key identity and checks the permission. The principal supplies tenant scope; the client cannot choose a tenant ID in the invoice body.
6. The synchronous route calls `InvoiceService.create_idempotent`; this is the application boundary, not the database implementation itself.
7. Repository transaction writes the local invoice and durable work (details in the database/idempotency lessons). The provider is called later by the worker, not in this route.
8. Route returns the model; FastAPI serializes it to JSON with status 201. Middleware adds correlation header/log data.

This is a conceptual path through the source. Dependency resolution/validation are framework-managed before the route function runs; do not assume every internal substep is literally a separate network round trip.

## 6. Which files own each responsibility?

| Concern | Source/function | Purpose |
|---|---|---|
| App composition | [`app/main.py::create_app`](../app/main.py#L38) | Instantiates/injects dependencies, middleware, router, lifespan and error handlers |
| HTTP route | [`app/api/v1.py::create_invoice`](../app/api/v1.py#L219) | Declares method/path, body, headers, response model, status and dependencies |
| Authentication/authorization | [`require_api_key`](../app/core/auth.py#L65), [`require_scope`](../app/core/auth.py#L109) | Builds tenant principal and enforces the requested scope |
| Request schema | [`InvoiceCreate`](../app/schemas/invoice.py#L39) | Validates invoice fields and the demo total calculation |
| Use-case coordination | `app/services/invoices.py::InvoiceService.create_idempotent` | Coordinates fingerprinted create/replay behavior |
| Persistence | `app/repositories/invoices.py::SqlAlchemyInvoiceRepository.create_idempotent` | Transaction and database uniqueness arbitrate local writes |
| Error contract | [`validation_error`](../app/main.py#L118), `conflict`, `not_found` | Converts known errors into stable JSON envelopes |
| Regression proof | [`tests/test_api.py`](../tests/test_api.py) | HTTP-level contract tests using FastAPI TestClient and isolated DB fixture |

`create_app(repository=...)` accepts injected dependencies; tests use this composition point to supply an isolated repository rather than relying on a production database.

## 7. REST methods and status codes in this project

- `POST /api/v1/invoices` returns **201** when the local invoice resource is created (also replays the original successful response for an idempotent duplicate). Its processing state indicates asynchronous work; 201 does **not** mean provider acceptance.
- `GET` invoice/list/status routes return **200** when the scoped resource/query succeeds.
- Missing resource maps to **404**. A key can be valid but lack the required scope, yielding **403**. Missing/invalid/expired/revoked credentials yield **401**.
- Duplicate business reference or same idempotency key with different content maps to **409**.
- Schema/header/query validation errors map to **422**. Request-size limit is **413**; quota exhaustion is **429** with `Retry-After` where configured.
- Database/auth storage unavailability can return **503**. In the synchronous provider-submission route, an outcome that may have happened but cannot be confirmed can return **504** with an uncertainty record. The main invoice-create endpoint queues work, so its ordinary provider timeout is handled asynchronously by the worker, not returned as a POST timeout.

Status codes are part of the client contract; a `200`/`201` only describes the HTTP resource operation, not every downstream business workflow.

## 8. Validation and defensive coding

[`InvoiceCreate`](../app/schemas/invoice.py#L39) forbids undeclared extra fields, constrains string lengths/list sizes, uppercases currency, and checks the demo total using `Decimal`. Float JSON values for money are explicitly rejected; clients send decimal strings such as `"50.00"`. `Idempotency-Key` has a bounded length and permitted character pattern at the route boundary.

`app/main.py` has handlers for validation, not-found, conflicts, database unavailability, provider unavailability, uncertain synchronous submission, framework HTTP errors, and unexpected errors. Known errors use an envelope with `code`, `message`, `details`, and `request_id`. Unexpected errors are logged server-side and return a generic message; internal exception details are not copied into the client response.

## 9. Why this design? Alternatives and tradeoffs

- **FastAPI/Pydantic:** typed Python interface, generated OpenAPI, route-level validation and test client. Tradeoff: framework behavior and dependency rules still need to be understood; annotations do not make business logic correct by themselves.
- **Synchronous `def` route:** suitable for these database/service calls. FastAPI dispatches normal sync endpoints via its worker-thread handling; do not add `async` unless the code path actually awaits async I/O. The mock webhook route is `async` because it reads request bytes asynchronously.
- **Async provider call in the create request:** would couple ERP latency and availability to the provider. InvoiceGuard instead commits durable work and lets a separate worker call it.
- **One generic endpoint or untyped dictionary:** superficially flexible but weaker discoverability/validation and more client ambiguity.
- **Other frameworks (Flask/Django/Starlette):** can implement the same contract; the project uses FastAPI, but does not claim it is universally best.

## 10. What would happen without the boundaries?

If validation, auth, route handling, service rules and SQL are mixed together, the endpoint becomes difficult to test and errors become inconsistent. If the route calls the provider before durably recording work, a process failure can lose work; if it holds the HTTP request open, the ERP inherits provider latency. If tenant identity came from an untrusted body field, cross-tenant access could result.

## 11. Interview answer (English)

“The FastAPI route declares a typed invoice body, an idempotency header, and scoped API-key dependencies. FastAPI validates the request, then the route calls a service that coordinates the idempotent create. The repository atomically stores the local invoice and durable job; the route returns HTTP 201 for the locally created resource, while a worker handles provider submission. I distinguish that acknowledgement from provider acceptance, and I use stable error envelopes and request IDs for diagnosis.”

Hinglish cue: **typed request → authenticated tenant/scope → service → atomic local write → 201 queued → worker/provider later**.

## 12. Interview questions

1. What exactly does HTTP 201 mean for `POST /api/v1/invoices`?
2. Why is tenant identity derived from the authenticated principal instead of the JSON body?
3. What is the difference between 401 and 403 here?
4. Where would you look to change invoice body validation? Where to change persistence?
5. Why does a provider timeout normally not make the invoice-create request return 504?
6. What does a response model do, and why does it not replace database constraints?

## Practice — answer before checking the source

Starting with a valid test payload in [`tests/test_api.py::valid_invoice`](../tests/test_api.py), explain the create request in your own words. Include one header, one validation rule, the principal/tenant, the service/repository boundary, the meaning of 201, and one error status. Then locate the corresponding assertions in `test_create_invoice_returns_201_and_correlation_id` and `test_missing_required_field_is_standardized_422`.

Do not run this against development or production data. The named tests use the repository's isolated database fixture.
