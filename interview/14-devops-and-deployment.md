# DevOps, CI/CD and deployment

## What exists and what has run

| Area | Repository evidence | Verified boundary |
|---|---|---|
| Continuous integration | `.github/workflows/ci.yml` | GitHub Actions run [48517977805](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48517977805) passed backend and frontend jobs for commit `4289156`. Backend lint/type check/dependency check/migrations/PostgreSQL tests and coverage all completed; frontend dependency install/typecheck/lint/tests/build completed. |
| Container image | `Dockerfile` | Multi-stage build configuration exists (web build, Python dependencies, runtime) and defines a non-root runtime. No Docker CLI/Desktop was available in the audited Windows environment, so no image build or container execution is verified. |
| Local orchestration | `docker-compose.yml` | Declares PostgreSQL, mock provider, one-shot locked migration, API and worker, along with health/dependency conditions and named volumes. YAML syntax was checked, but Compose schema/runtime behavior has not been verified by `docker compose up`. |
| Cloud topology | `render.yaml` | Describes a paid Render web API, worker, private mock provider, PostgreSQL 16, persistent provider disk, generated webhook secret, and pre-deploy migration. No service was provisioned, no billing approval recorded, and no public URL or deployment smoke test exists. |
| Production mode | `app/core/config.py` and configuration tests | `APP_ENV=production` fails closed because a production provider is not implemented. Portfolio configuration deliberately uses the mock provider. |

CI is the only deployed automation result verified here. A Dockerfile, Compose file, or Render blueprint is an intended recipe, not evidence that an image runs or that cloud configuration is valid.

## CI pipeline walkthrough

The workflow triggers on pushes to `main`, pull requests, and manual dispatch. It uses separate backend and frontend jobs:

1. Backend runs on Ubuntu with PostgreSQL 16 as a service and a dedicated `invoiceguard_test` database.
2. It installs the project plus database, test, provider and quality extras.
3. Ruff lint, Pyright, `pip check`, and an Alembic upgrade from an empty schema run before pytest.
4. The PostgreSQL-backed suite runs under coverage for `app,mock_provider`; coverage is reported even if an earlier step fails.
5. Frontend installs from `web/package-lock.json` with `npm ci`, then type-checks, lints, tests, and creates a production build.

The jobs establish repeatable quality gates for that commit and runner image. They do not build the Dockerfile, validate Compose, deploy to Render, test cloud networking, or prove production behavior. No deployment job is present in this workflow.

## Compose networking and persistence

Compose places services on a shared network. Inside a container, `localhost` refers to that same container. Therefore API and worker use `db`/`mock-provider` service DNS names to reach PostgreSQL and the mock provider; `localhost` is used only for a process's own health endpoint. The PostgreSQL host mapping is `127.0.0.1:55433` to container port `5432`; the API is bound on `127.0.0.1:8000`. Binding host ports to loopback keeps those published endpoints local to the machine.

Named volume `invoiceguard_postgres_data` stores PostgreSQL data, and `invoiceguard_mock_data` persists the mock provider's SQLite state at `/app/.local`. Removing containers does not by itself remove named volume contents. `docker compose down -v` removes volumes and their stored state, so it is a destructive cleanup command and should only be used when that data is disposable.

Startup dependencies are health/completion based: migration waits for a healthy database; API and worker wait for successful migration and a healthy mock provider. The migration is a one-shot service invoking `scripts.migrate_with_lock`, which serializes schema upgrades. Compose syntax checks alone cannot prove that dependency conditions, mounted storage, entrypoints, or health checks work at runtime.

## Render topology and its limits

The blueprint configures a web API with `/ready`, a background worker, a private mock provider, and managed PostgreSQL 16. API and worker share the Dockerfile but use different commands. Pre-deploy commands run the locked migration. Render private service references wire the API to the mock; generated secret configuration is used for webhook signing. The plan values are paid plans and deployment needs billing approval.

This topology is suitable as a portfolio demonstration only while `PROVIDER_MODE=mock`. It does not connect to a real payment processor. Provisioning it without an implemented production provider would not make the system production-ready; production mode intentionally refuses that configuration.

## Interview answer: CI versus deployment

“CI runs repeatable quality gates against a change: install locked dependencies, lint and type-check, validate migrations, test against PostgreSQL, and build the frontend. Deployment takes a verified artifact, configures secrets and networking, runs migrations safely, checks health, and monitors rollout. InvoiceGuard has a green GitHub Actions CI run. Its Docker, Compose, and Render deployment recipes have not been executed, so I do not claim a deployed service.”

Hinglish: YAML pipeline ka recipe hai. GitHub Actions ka successful run CI execution ka proof hai. Dockerfile image build ka proof nahi, aur Render blueprint live deployment ka proof nahi.

## Practice

1. Explain why Compose API uses hostname `db` and why its own health check uses `127.0.0.1`.
2. Which files/configuration prove CI ran, and which claim is still unverified?
3. Describe what data survives container recreation and what `down -v` would erase.
4. Explain why a green CI run cannot support a claim of Docker or cloud deployment.
5. What has to change before a real production-provider deployment can be claimed?

Answer first, then use the source links and [deployment report](../docs/DEPLOYMENT_TEST_REPORT.md) to check your explanation. Do not mark the lesson practiced until you can distinguish configured, executed, and deployed states.
