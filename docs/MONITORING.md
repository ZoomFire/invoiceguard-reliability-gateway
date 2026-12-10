# Monitoring and health signals

## Current application signals

- `GET /health` reports that the FastAPI process responds; it does not establish database readiness.
- `GET /ready` executes the configured repository readiness check and returns 503 when PostgreSQL is unavailable.
- Structured application logs include request IDs and operation information. The worker stores heartbeat state and processing jobs; `/api/v1/metrics` exposes bounded database-derived queue counts and completion latency after authorization.
- The mock provider offers `/health` and private `/v1/stats`; its hosted service has no public ingress.

## Planned Render checks

- Web service health path: `/ready` so a new instance must reach PostgreSQL before receiving traffic.
- Provider private service listens on 8010 and uses a container health probe at `/health`.
- Worker is a continuous background process and has no HTTP listener. Use structured logs, durable heartbeat/job state, and platform process/restart events.

## Not implemented or not verified

There is no external metrics backend, tracing, alert policy, paging rotation, SLO, queue-age alert, synthetic monitoring, or backup alarm configured. Do not interpret local `/api/v1/metrics` as central monitoring. These gaps block enterprise production readiness.
