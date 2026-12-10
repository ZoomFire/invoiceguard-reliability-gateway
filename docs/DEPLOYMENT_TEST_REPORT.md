# Deployment test report

## Status

No container build, cloud provisioning or public deployment was performed. Docker and Docker Compose are not installed in the available Windows environment. GitHub Actions run [48499355306](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48499355306) now passes both CI jobs after the outage tests were made port-independent. The paid Render topology requires billing approval. Therefore there is no image size, cloud URL, deployed latency or deployment smoke-test result to report.

## Verified before container work

Phase 8 evidence is recorded in [TEST_REPORT.md](TEST_REPORT.md), [BASELINE_REPORT.md](BASELINE_REPORT.md), and [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md). The final local regression now has **66 backend tests passed**, **7 frontend tests passed**, and **80% backend statement coverage**. These are not Docker/cloud results.

## Phase 9 artifacts awaiting validation

- `Dockerfile` builds the React app, installs Python dependencies in a builder stage, and runs a non-root shared image.
- `docker-compose.yml` defines PostgreSQL, one-shot locked migration, API, background worker and isolated mock provider with named volumes.
- `.github/workflows/ci.yml` defines backend PostgreSQL integration and frontend quality jobs.
- `render.yaml` defines a paid, private-network Render portfolio topology.
- `scripts/migrate_with_lock.py` serializes Alembic migrations across services.

The YAML files passed a local YAML syntax/format check, and the locked migration runner completed against the isolated test database. Dockerfile, Compose schema/runtime, CI execution, and cloud configuration remain unvalidated until Docker and a GitHub remote are available. No successful deployment is claimed.
