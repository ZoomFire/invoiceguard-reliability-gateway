# Portfolio deployment security

## Implemented in the prepared topology

- The public service exposes only FastAPI/React over the hosting platform's HTTPS endpoint. The database and mock provider use private networking; the local Compose database binds only to `127.0.0.1`.
- `APP_ENV=portfolio` is distinct from `production`; it fixes `PROVIDER_MODE=mock`. The existing production mode remains rejected by settings validation until real provider and safe worker behavior exist.
- No API key is placed in React bundles or public config. Workspace APIs continue to require scoped API keys; no visitor-shared administrator key is generated.
- The mock provider accepts signed webhook destinations only at loopback in development/test or the exact private API service host in portfolio mode. The simulator service is private in the hosted Blueprint.
- The mock provider's SQLite state is mounted on an explicit persistent disk. PostgreSQL is the application system of record.
- Docker runs as a non-root UID, excludes `.env*` from build context, and uses a multi-stage frontend/backend build. CI has read-only repository permissions and no deploy secrets.
- The mock scenarios are not exposed in portfolio mode. Compose applies a low per-process API limit; this is not a distributed abuse-prevention system.

## Remaining risks / blocked controls

- This is a portfolio demo, not an approved financial production system. No real tax authority or Marmin API is connected.
- Authentication is API-key based, not an identity/login system. Visitors cannot use operational workspace functions without their own key; do not seed a shared key.
- Rate limiting is process-local. Keep one API instance until a shared limiter and session-specific public demo model are implemented.
- No WAF, central alerting, secret rotation process, penetration test, Python dependency scanner, backup restore drill, or incident response SLA has been verified.
- Render free services and database are not acceptable for durable invoices. The intended paid database/service deployment requires explicit billing approval.
- Never place invoice/customer data in the demo. Use synthetic records only.

## Secret checklist

1. Keep `.env`, `.env.docker`, provider credentials and database connection strings out of Git.
2. Use provider-managed environment secrets or generated secrets; inspect resolved values in the dashboard without copying them into chat/logs.
3. Rotate any credential exposed in terminal output or a commit.
4. Do not enable public webhook simulation on an internet-facing mock-provider service.
5. Confirm public demo traffic cannot select provider destinations or mock failure headers.
