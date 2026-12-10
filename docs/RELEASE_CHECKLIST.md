# Phase 9 release checklist

Status applies to this checkout as of 9 December 2026. `PASS` means verified locally; `BLOCKED` means external or Docker validation is still required.

| Check | Status | Evidence |
|---|---|---|
| Backend tests | PASS (Phase 8 baseline) | 62 PostgreSQL-backed tests passed; rerun after Phase 9 edits required. |
| Frontend tests | PASS (Phase 8 baseline) | 7 Vitest tests passed; rerun after Phase 9 edits required. |
| Type checking / lint / production build | PASS (Phase 8 baseline) | Prior verified; Docker image build itself remains unavailable. |
| Integration tests | PASS locally | PostgreSQL, provider simulator and webhook integration paths; cloud not tested. |
| Docker image build | BLOCKED | Docker CLI/engine is not installed in this environment. |
| Compose startup and service communication | BLOCKED | Requires Docker Desktop; manifests prepared, not executed. |
| GitHub repository and Actions | BLOCKED | No Git remote configured; workflow file added but not run by GitHub. |
| Hosting account / billing approval | BLOCKED | No infrastructure provisioned; paid baseline estimated, no billing enabled. |
| Cloud startup / managed PostgreSQL / migrations | BLOCKED | Render Blueprint is prepared, no resources exist. |
| Background worker / private provider in cloud | BLOCKED | Local Compose/Render configuration prepared, not run. |
| Authentication / tenant isolation | PASS for tested API scope | Existing scoped API keys and tenant checks; no browser identity system. |
| Public demo safety | PARTIAL | No shared API key; public product pages are safe; workspace remains gated. No public interactive tenant demo. |
| HTTPS / monitoring | BLOCKED | Platform TLS/monitoring only after actual provisioning. |
| Responsive website | PASS locally | 160 local route/viewport geometry checks; not deployed evidence. |
| Invoice, duplicate prevention, retry, webhook cloud workflows | BLOCKED | Verified locally in prior phase only; no deployed workflow was run. |
| Verified public URL | BLOCKED | No URL exists; none is claimed. |

Release must remain blocked until image and Compose verification, CI passes on GitHub, billing is authorized, services are provisioned, and deployed synthetic smoke tests pass.
