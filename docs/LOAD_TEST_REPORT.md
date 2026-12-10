# Load test report

## Controlled test performed

`python scripts/benchmark_api.py` performed a bounded local concurrency/spike experiment at 1, 10, 25, 50, and 100 simultaneous clients for a single idempotency key per case. Each case used a fresh tenant API key, synthetic invoice reference and stable request key. It checked HTTP statuses and queried PostgreSQL for invoice/job/key-claim counts. The maximum was 100 threads for one short burst; no sustained or public traffic was generated.

At concurrency 100: 100 requests, 100 expected 201 responses, 1 created invoice, 99 replays, 1 queued job, 1 durable idempotency claim, and 0 unexpected failures. Throughput was 70.42 responses/s and p95 1,184.93 ms in that one run. The report does not infer production capacity.

## Workloads not run

- Locust is not installed in `.venv`; no long-duration ramp, mixed-workload, stress, spike recovery, or soak run was performed.
- No active multi-worker provider throughput, worker crash during real network I/O, database outage under load, or production provider was tested in Phase 8.
- Existing worker/provider reliability tests exercise leases, fencing, retry exhaustion and ambiguous response recovery; see `docs/TEST_REPORT.md`. Deterministic tests are not equivalent to OS-level chaos experiments.
- CPU, memory, DB connection count, and time-series queue backlog were not sampled in the API burst.

## Safety and repeatability

The script only accepts a distinct loopback PostgreSQL database whose database name ends in `_test`; its current run verified `invoiceguard_test`, migration `20261209_07`. It creates and deletes UUID/run-prefixed synthetic data and temporary test API keys. The post-run database check found zero remaining Phase 8 benchmark invoice and idempotency rows.
