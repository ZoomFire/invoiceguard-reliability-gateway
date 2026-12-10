# REST API fundamentals

> This document's status-code examples describe the early Phase 1 API. Later phases added API-key authentication, rate limiting, the worker/provider integration and standardized availability errors. For current behavior, see [the API routes](../app/api/v1.py) and [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md).

## Analogy and definition
A restaurant menu defines what can be ordered and the waiter follows known actions. An API contract similarly defines the resources, request shapes, responses, and errors a client can use. REST is an architectural style for networked systems centered around resources and a uniform interface; an API that uses HTTP is not automatically RESTful in every detail.

## REST architectural constraints
- **Client/server separation:** interface code and server data/rules have separate roles.
- **Stateless requests:** each request carries what the server needs to understand it; server-side stored resources are still allowed.
- **Cacheability:** responses should say whether intermediaries may reuse them; current invoice responses do not add cache directives.
- **Uniform interface:** consistent resource identification, methods, representations, and self-descriptive messages.
- **Layered system:** clients need not know whether a proxy, gateway, or service sits behind the endpoint.
- **Code on demand:** optional REST constraint where a server sends executable code; this API does not use it.

Our API follows several of these ideas but is a small HTTP/JSON API and does not claim strict REST maturity or hypermedia support.

## InvoiceGuard resource and endpoints
An **invoice** is a resource. An **endpoint** is a network path plus a method, such as `POST /api/v1/invoices`. Path parameters identify a specific resource; query parameters select/filter a collection.

| Method | Common intent | Safe? | Idempotent? | InvoiceGuard example |
|---|---|---:|---:|---|
| GET | Read | Yes | Yes | `GET /api/v1/invoices/{id}` |
| POST | Create or submit an operation | No | Usually no | `POST /api/v1/invoices` |
| PUT | Replace a full resource | No | Yes | Could replace a future editable invoice resource |
| PATCH | Partially update | No | Not necessarily | Could update a draft field |
| DELETE | Remove resource | No | Yes | Could delete a draft; not implemented |

Safe means the request is intended not to change server state. Idempotent means repeating the same request has the same intended effect as doing it once. HTTP method semantics alone do not guarantee correct application behavior.

## Request/response pieces
- **Path:** `/api/v1/invoices/{invoice_id}` selects the resource.
- **Query:** `?page=2&page_size=20` controls collection pagination.
- **Headers:** metadata such as `Content-Type: application/json` and `X-Request-ID`.
- **Body:** invoice JSON, used by POST/PATCH/PUT.
- **Response headers:** include `X-Request-ID` for log correlation.
- **Response body:** invoice JSON, a list page, or a standardized error object.
- **Status code:** summarizes the result category for clients and intermediaries.

## Status codes with InvoiceGuard examples

| Code | Meaning | Example |
|---|---|---|
| 200 | Request succeeded | Existing invoice retrieved. |
| 201 | Resource created | Invoice and items committed to PostgreSQL. |
| 202 | Work accepted but not finished | Future queued provider submission; not used in Phase 1. |
| 204 | Success with no response body | Future deletion of a draft; not used. |
| 400 | Request cannot be accepted as a well-formed request | An HTTP server/proxy rejects malformed HTTP framing before the app; this API does not deliberately emit 400. JSON/body validation is mapped to 422 here. |
| 401 | Authentication is missing or invalid | Future missing/invalid API key; auth not implemented. |
| 403 | Identity is authenticated but not allowed | Future tenant/user lacks permission; auth not implemented. |
| 404 | Resource not found | Unknown invoice ID. |
| 409 | Current state conflicts with operation | Database unique constraint rejects a duplicate tenant/reference pair. |
| 422 | Request parsed but fields/business constraints fail | Negative quantity, missing buyer, or mismatched total. |
| 429 | Client exceeded a rate limit | Future API rate limit; not implemented. |
| 500 | Unexpected application failure | Unhandled internal error. |
| 502 | Gateway received invalid upstream response | Future provider adapter received a bad upstream response. |
| 503 | Service unavailable | Future dependency/readiness failure; not currently returned for normal requests. |
| 504 | Gateway timed out waiting on upstream | Future provider timeout; no provider call exists yet. |

## REST and alternatives
- **SOAP:** protocol with XML envelopes and formal service contracts; common in some enterprise integrations but more verbose.
- **GraphQL:** clients request shaped fields through a query schema; useful for flexible graph-shaped reads, with added query governance and caching considerations.
- **gRPC:** RPC over HTTP/2, commonly with Protocol Buffers; efficient typed service-to-service calls, less direct for browser/manual inspection.
- **REST/JSON:** broad tooling and easy inspection; payloads can be verbose and resource semantics need careful design.

We use version prefix `/api/v1` so incompatible future API changes can be introduced as another version. This is simple but means the server may eventually maintain multiple versions.

## Pagination and contracts
`GET /api/v1/invoices?page=2&page_size=20` returns `items`, `page`, `page_size`, and `total`. Offset pagination is beginner-friendly but can become slower or unstable as collections grow/change; cursor pagination is a later option. Pydantic schemas produce an OpenAPI contract, which Swagger UI displays at `/docs`.

## Invoice validation rules in this demo
Money is represented with `Decimal`, not binary floating point. Binary floats cannot exactly represent many decimal fractions (for example 0.1). Clients should send decimal strings. Nested `Party` and line item models validate structure and field constraints; cross-field validation recalculates total. Demo rule: each `quantity × unit_price` line extension is rounded to two decimal places with half-up rounding; supplied tax amounts are added; client `total_amount` must match. This is an educational rule, not tax or regulatory compliance. The tax amount is supplied per line; no jurisdiction-specific tax calculation is claimed.

Required fields include reference, seller, buyer, currency, issue date, at least one line and total. Seller/buyer tax IDs and emails are optional. Extra fields are rejected to catch client typos. Schema validation checks types/ranges; business validation checks relationships and calculations.

## Common mistakes
- Returning 200 for every outcome.
- Treating a duplicate as success without checking the original payload.
- Trusting totals computed only in a browser.
- Calling 202 “completed.”
- Treating every validation failure as HTTP 400; FastAPI convention here uses 422.

## Revision summary
Methods express intent; paths name resources; status codes communicate outcomes. An API contract describes requests, responses, and errors. InvoiceGuard uses versioned HTTP/JSON endpoints and server-side decimal/cross-field validation.

## Executed API examples
With the server running, create the example invoice using cURL:

```powershell
curl.exe -i -X POST http://127.0.0.1:8000/api/v1/invoices `
  -H "Content-Type: application/json" `
  -H "X-Request-ID: 34ef1c8f-50fb-4a1a-b146-2158ad5e5e00" `
  --data-binary "@examples/invoice.json"
```

Observed status: 201; returned `total_amount` was `"118.00"`, `currency` was `"INR"`, and the response included a generated UUID, `status: received`, UTC `created_at`, and matching `X-Request-ID`. A follow-up GET returned 200. `GET /api/v1/invoices?page=1&page_size=10` returned 200 with `total: 1`. Missing ID returned 404. Missing buyer, negative quantity, and mismatched total each returned standardized 422 errors. `/docs` returned 200. The server log used the request ID supplied on the successful POST.
