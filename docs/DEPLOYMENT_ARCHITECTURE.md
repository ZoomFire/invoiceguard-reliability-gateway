# InvoiceGuard deployment architecture

## Decision

Target Render for a **portfolio demo**, using the same Docker image for three isolated service processes plus one managed PostgreSQL database. The API web service serves the existing Vite production build from FastAPI on the same origin. A dedicated worker polls durable PostgreSQL jobs. A private service runs the independent mock provider; its SQLite state uses a persistent disk. PostgreSQL and the mock provider have separate persistence and transaction boundaries.

```mermaid
flowchart LR
  B[Interviewer browser] -->|HTTPS / platform TLS| A[Render web: FastAPI + React dist]
  A -->|private DB connection| P[(Render PostgreSQL)]
  W[Render background worker] -->|claim jobs / persist outcome| P
  W -->|private HTTP| M[Private mock-provider service]
  M -->|signed webhook / private HTTP| A
  M --> V[(provider SQLite on persistent disk)]
```

The database and provider simulator are not public HTTP services. Browser traffic is same-origin with the API, so the frontend does not need a separately configured CORS origin. `/ready` protects web-service rollout; a migration pre-deploy command runs under a PostgreSQL advisory lock so overlapping service deploys serialize schema changes.

## Why this fits the current code

- `app/main.py` mounts `web/dist` when present; the Docker image builds that existing frontend and copies the output into the API image.
- The API, worker and independent provider already have separate process entry points. They can share a single immutable image while running different commands.
- PostgreSQL remains the durable queue and invoice source of truth. The mock provider remains an independent HTTP process with its own SQLite store.
- `APP_ENV=portfolio` is an explicit demo configuration using only the mock provider. `APP_ENV=production` remains fail-closed until a real provider adapter and production-safe worker policy exist.
- The workspace remains key-gated. No API key is embedded in browser assets and no cross-visitor demo tenant is exposed.

## Required hosted plan and cost

The minimum Render configuration found during Phase 9 research is three always-on 0.5 CPU / 512 MB services (web, worker, private mock provider) at $7/month each, a 0.1 CPU / 256 MB managed PostgreSQL compute plan at $6/month, plus 1 GB provider disk at $0.25/month and database storage at the published per-GB rate where charged. Budget **about $27.55/month at the listed compute and 1 GB storage rates**, before taxes, extra bandwidth/build usage, or plan changes. Verify the dashboard estimate before creating anything. It is not a free deployment.

Render free web services suspend after 15 idle minutes, free databases expire after 30 days and lack backups, free services cannot receive private-network traffic, and private/background service types are not free. This makes the all-free topology unsuitable for a durable, working queue demo.

## Deliberate portfolio limitations

This is not an enterprise financial production design. There is no real provider, no public demo API credential, no multi-instance rate limit, and no SLO/on-call system. Public product pages remain explorable; authenticated workspace actions remain gated. Mock failure selection remains restricted to local development/test. The mock provider's signed webhook simulator can reach only loopback in local/test or the exact private API service in portfolio mode.

## Deployment status

Architecture and infrastructure-as-code are prepared, but nothing has been provisioned. GitHub Actions run [48509978216](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48509978216) passed on `5639d47` (67 backend tests, 81% CI coverage). Docker is not installed, and Render billing/provisioning has not been approved. See [hosting comparison](HOSTING_COMPARISON.md), [release checklist](RELEASE_CHECKLIST.md), and [deployment test report](DEPLOYMENT_TEST_REPORT.md).
