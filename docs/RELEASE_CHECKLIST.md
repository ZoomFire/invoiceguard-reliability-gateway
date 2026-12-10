# Phase 9 release checklist

Status applies to this checkout as of 10 December 2026. `PASS` means verified locally; `BLOCKED` means external or Docker validation is still required.

| Check | Status | Evidence |
|---|---|---|
| Backend tests | PASS locally; CI rerun pending | 66 PostgreSQL-backed tests pass locally after replacing fixed outage-test ports; first GitHub Actions run failed those two port assumptions. |
| Frontend tests | PASS locally and in first CI run | 7 Vitest tests; first GitHub Actions frontend job passed. |
| Type checking / lint / production build | PASS locally and in first CI run | Ruff/Pyright pass locally; GitHub backend lint/type and frontend type/lint/build all passed. Docker image build remains unavailable. |
| Integration tests | PASS locally | PostgreSQL, provider simulator and webhook integration paths; cloud not tested. |
| Docker image build | BLOCKED | Docker CLI/engine is not installed in this environment. |
| Compose startup and service communication | BLOCKED | Requires Docker Desktop; manifests prepared, not executed. |
| GitHub repository and Actions | PARTIAL | Public remote is configured; first Actions run passed frontend and failed two backend outage tests due to a fixed-port assumption. Corrected tests pass locally; rerun is pending. |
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
