# Local container and hosted operations runbook

## Local Docker Compose

Docker Desktop with Linux containers is required. This checkout has no Docker CLI, so commands below are prepared but not yet executed.

```powershell
Copy-Item .env.docker.example .env.docker
# Edit .env.docker and replace both placeholder secret values with random local values.
docker compose --env-file .env.docker config
docker compose --env-file .env.docker up --build -d db mock-provider migrate api worker
docker compose --env-file .env.docker ps
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/ready
Invoke-WebRequest http://127.0.0.1:8000/docs
```

`db`, `api`, `worker`, and `mock-provider` are Compose DNS names. `localhost` inside a container refers to that same container. The migration service exits after `upgrade head`; API and worker wait for its successful completion. Postgres data is in named volume `invoiceguard-local_invoiceguard_postgres_data`, provider records are in `invoiceguard-local_invoiceguard_mock_data`. Do not run `down -v`; that deletes local persisted state. `docker compose ... down` stops services while retaining named volumes.

Run the invoice workflow only with an API key you created in this local environment. The protected workspace has no seeded credential. To inspect logs: `docker compose --env-file .env.docker logs --tail=100 api worker mock-provider migrate`. To restart a process without deleting data: `docker compose --env-file .env.docker restart api worker mock-provider`.

## Hosted Render operations (not yet provisioned)

- Check `/health` for process liveness and `/ready` for PostgreSQL readiness.
- Check deploy logs and worker logs before retrying a failed release.
- Confirm the observed Alembic revision using a private database session; never print the database URL.
- Inspect worker heartbeat and queue metrics with a scoped operator key, if separately provisioned.
- Keep a single API instance while request throttling is process-local.
- Use only synthetic demo invoice records. Keep the mock provider private and preserve its attached disk.
- Confirm current plan, usage, backups, retention and expiration dates in the provider dashboard each month.
