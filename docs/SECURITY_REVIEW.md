# Phase 8 security review

## Verified controls

- Test suite covers missing, invalid, expired and revoked API credentials; scope denial; tenant-hidden invoice reads; signed webhook tampering, timestamp expiry, deduplication and ordering; request size/rate limit paths; and key digest storage.
- Production mode now fails configuration validation until a production provider adapter and production-safe worker mode exist. Local `development`/`test` mock modes remain available.
- Mock scenarios are limited by API code to local development/test; simulation sending is opt-in and false by default.
- `.env` is ignored and not tracked by Git; `.env.example` contains placeholders. The existing `.vscode/` user directory remained untouched. No credential values were printed during checks.
- `npm audit --audit-level=low`: 0 reported vulnerabilities across the installed frontend dependency tree at scan time.
- The built browser bundle contains no embedded API key in source configuration; UI keys are held in React memory only (source review).

## Limits and blocked checks

- Python dependency vulnerability scanning (`pip-audit`) and Bandit were not run. Ruff and Pyright checks later passed as part of Phase 9 local verification; neither is a vulnerability scanner. `npm audit` covers known advisories in npm's current advisory database, not code security or runtime behavior.
- No complete historical-secret scanner (for example, Gitleaks) or full Git-history content scan was available; this is not a claim that all historical commits are secret-free.
- No penetration test, fuzz test, external attack-surface scan, CSP audit, TLS/deployment review, or formal OWASP assessment was performed.
- API rate limits are per process, not distributed. Tenant enforcement is application-level, not PostgreSQL RLS. No interactive browser session system or secret manager exists.
- No real provider credentials or calls were used. Mock HMAC/protocol is not proof of Marmin compatibility.

## Release interpretation

Security controls and tests are meaningful portfolio evidence, but they do not make this a deployable financial processing service. Production mode intentionally rejects startup until provider and operational prerequisites are delivered.
