# Authorization matrix

| Route | Auth | Scope | Tenant boundary |
|---|---|---|---|
| `GET /health`, `GET /ready`, `GET /api/v1` | Public | — | No tenant data |
| `POST /api/v1/invoices` | API key | `invoices:write` | Creates only for principal tenant; idempotency unique within tenant |
| `GET /api/v1/invoices*` | API key | `invoices:read` | Tenant predicate; absent/cross-tenant IDs both 404 |
| Provider submission routes | API key | `invoices:read` or `invoices:write` | Join to invoice and tenant |
| Jobs list/detail | API key | `jobs:read` | Tenant predicate |
| Invoice event history | API key | `audit:read` | Invoice and audit tenant predicates |
| `POST /invoices/{id}/retry` | API key | `admin:recovery` | Tenant predicate plus local/test environment and state check |
| `GET /metrics` | API key | `ops:read` | Queue aggregates tenant-scoped |
| `GET /workers/health` | API key | `admin:ops` | Global worker metadata |
| Mock webhook receiver | HMAC, not API key | Provider account mapping | Account-to-tenant mapping from database |

`*` is supported for local owner-created keys only as a scope grant; normal client keys should receive least privilege. API controls are server-side and cannot be bypassed by hiding frontend controls.
