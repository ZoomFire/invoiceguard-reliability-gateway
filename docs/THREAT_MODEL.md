# InvoiceGuard threat model

## Assets

Tenant invoices and line items; provider submission identifiers/status; idempotency results; API key metadata; webhook signing secret; webhook inbox and audit history; worker/queue state.

## Actors and trust boundaries

- ERP clients are untrusted network callers. Their API key is an identity, but each key grants only its assigned scopes and tenant.
- Marmin and the local mock provider are external HTTP peers. A webhook is untrusted until its signature and account mapping are checked.
- FastAPI is the online boundary; PostgreSQL is the durable source for tenant and queue state; worker processes are trusted internal actors that can still fail or race.
- Local owner scripts are privileged and must remain outside public HTTP routes.

```mermaid
flowchart LR
  ERP[ERP client] -->|API key| API[FastAPI auth + scope]
  API -->|tenant-scoped SQL| PG[(PostgreSQL)]
  PG --> W[Worker]
  W --> Mock[Independent mock provider]
  Mock -->|signed callback| WH[Webhook receiver]
  WH -->|verified account + inbox commit| PG
  Admin[Local owner CLI] -->|issue/revoke/map| PG
```

## Abuse cases and controls

| Abuse case | Impact | Defense / test |
|---|---|---|
| Stolen or guessed API key | Unauthorized invoice access or writes | 256-bit random secret, digest at rest, scopes, expiry, revocation, rate limit |
| Cross-tenant object ID | BOLA/data leak | Every public data query applies principal tenant; test B gets 404 for A's invoice |
| Under-scoped client invokes operations | Recovery/metrics exposure | Explicit scope dependencies; 403 regression test |
| Forged/modified webhook | False invoice status | Raw-body HMAC, timestamp skew, constant-time compare, size/schema checks |
| Replayed or conflicting webhook | Duplicate transition or event poisoning | Provider/account/event unique key; identical digest is acked; changed digest is 409 |
| Old webhook after terminal result | Invoice regression | Revision guard for mock; terminal-state guard and row locking |
| Oversized body / request flood | Memory/DB pressure | Streaming body cap and process-local token bucket; public-scale distributed quota deferred |
| Callback URL abuse | SSRF from mock provider | Only fixed webhook path on loopback, no redirects, no proxy inheritance |
| Secret leakage through logs/Git | Credential takeover | Allowlisted metadata logs, ignored `.env`, placeholder template, no secrets in errors |

## Assumptions and residual risk

API authentication is only as safe as key handling and database access. Tenant authorization is application-enforced rather than RLS-enforced. The webhook sender uses one configured mock secret and account mapping; production should use per-integration secrets with rotation and an account-specific provider contract. Process-local rate limiting resets on restart and is not coordinated across replicas. Threat modeling is not a security certification.
