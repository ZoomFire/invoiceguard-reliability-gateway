# DevOps and deployment interview

## Actual state

`Dockerfile` contains a React build stage, Python dependency builder, and non-root runtime image shared by API/worker/mock processes. `docker-compose.yml` describes PostgreSQL, mock provider, locked migration, API and worker. `.github/workflows/ci.yml` describes PostgreSQL-backed backend quality/tests and frontend tests/build. `render.yaml` describes a paid portfolio topology.

These are configuration artifacts. Docker is not installed and no image has been built. The public GitHub remote is configured; its first Actions run passed frontend checks and failed two backend outage tests because they assumed a local-only port. Those tests now use a dynamically selected unused port and pass locally; remote rerun is pending. No cloud service or public URL exists. `APP_ENV=production` deliberately fails closed.

## Interview answer: what is CI vs deployment?

“CI runs repeatable quality gates against a change: install locked dependencies, lint/typecheck, test against PostgreSQL, and build the frontend. Deployment packages the verified artifact, supplies environment configuration and secrets, runs migrations safely, checks readiness, and monitors or rolls back. A workflow file alone is not evidence that the pipeline executed.”

Hinglish: YAML file pipeline ka recipe hai; GitHub par run green hua tabhi CI execution verified kahenge. Dockerfile bhi image build hone ka proof nahi.

## Practice

Explain why Compose service `api` reaches PostgreSQL at hostname `db` rather than `localhost`; identify named volumes and loopback host ports. Then tell an interviewer exactly what is blocking deployment without suggesting a workaround to Windows security policy.
