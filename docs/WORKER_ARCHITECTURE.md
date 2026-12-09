# Worker architecture

Run `python -m app.worker` in a process separate from the FastAPI API. It connects to the same PostgreSQL database and the independent local provider mock. API processes enqueue and report state; worker processes claim, submit, reconcile, and persist outcomes.

## Local lab

Terminal 1 starts PostgreSQL and applies migrations:

```powershell
./scripts/setup_local_postgres.ps1
./scripts/migrate.ps1 -Database development
```

Terminal 2 starts the mock:

```powershell
python -m uvicorn mock_provider.main:app --host 127.0.0.1 --port 8010
```

Terminal 3 starts API with `PROVIDER_MODE=mock` and `MOCK_PROVIDER_BASE_URL=http://127.0.0.1:8010`:

```powershell
./scripts/start_api.ps1
```

Terminal 4 starts the worker with the same settings:

```powershell
python -m app.worker
```

Create a unique invoice using `examples/invoice.json` and `Idempotency-Key`. The API responds with `processing_status: queued`. Read `/api/v1/jobs`, `/api/v1/invoices/{id}/events`, `/api/v1/metrics`, and `/api/v1/workers/health`; the worker will transition the invoice to `accepted`. Repeating creation with the same key does not enqueue another provider call. `python -m app.worker --once` processes at most one currently eligible item; `--drain` processes all currently eligible items and exits.

For ambiguity experiments, send `X-Mock-Scenario: after_accept_timeout` when creating the invoice. The first POST is accepted by the mock but the response is lost. The queue changes to reconciliation; the next worker pass looks up the stable reference and reaches `accepted` without a duplicate provider record. `before_accept_timeout` demonstrates a different timeout where reconciliation finds no record; only the mock's documented strongly consistent lookup allows safe resubmission.

For a bounded local comparison, use `python scripts/benchmark_worker.py`. It creates two batches of ten synthetic invoices, processes one with one worker process and one with two concurrent worker processes, and reports elapsed throughput, end-to-end p50/p95 and mock record/call deltas. It writes only local logs under ignored `.local/`. This small sample is an exercise, not a capacity benchmark.

## Shutdown and lease behavior

SIGINT/SIGTERM stops polling and records a stopping heartbeat. An in-flight synchronous request completes before graceful shutdown. Abrupt termination leaves a lease and execution stage in PostgreSQL. A later worker recovers the row after lease expiry. Before the external-start marker it can submit again; after that marker it must reconcile first. Fencing rejects stale writes from the previous worker.

This simple implementation has no asynchronous concurrency within one worker and no lease renewal. Set lease time longer than the bounded HTTP timeout plus local processing overhead. A production implementation would renew long work, coordinate shutdown with orchestration deadlines, and alert on stale heartbeats and oldest-ready age.
