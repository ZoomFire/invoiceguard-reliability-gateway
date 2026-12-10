# Rollback strategy

## Application rollback

Render retains deployment history and supports rollback to a previous healthy deploy. For an application-only failure, stop new deploys, inspect health/logs, and roll the API, worker and provider service back to a mutually compatible image revision. Verify `/health`, `/ready`, worker heartbeat, job queue and synthetic invoice state afterwards. Do not issue repeated retries until checking whether a provider call was already accepted; use the existing reconciliation path for ambiguous outcomes.

## Database compatibility

Database schema rollback is not automatic. Current Alembic downgrades are a development/test tool, not an approved production recovery plan. Prefer expand/contract migrations that allow the previous app version to run. The migration command is serialized by PostgreSQL advisory lock. Before a destructive or incompatible migration, require a tested backup/restore procedure and an explicit incident decision. Never use `docker compose down -v` as a rollback; it deletes local database/provider volumes.

## Portfolio demo recovery

1. Disable auto deploy or pause traffic if data integrity is uncertain.
2. Identify the last healthy app image/release and exact failed migration.
3. Preserve database and provider disk state; capture provider logs and deployment IDs.
4. Roll application processes to the compatible version.
5. Restore a managed backup only if needed and only after checking the recovery point and intended database.
6. Verify readiness, idempotent invoice lookup, worker queue state, provider reference lookup, signed webhook dedup, and tenant isolation with synthetic records.
7. Document the incident and only then resume deploys.

No cloud rollback or restore drill has been executed in this repository.
