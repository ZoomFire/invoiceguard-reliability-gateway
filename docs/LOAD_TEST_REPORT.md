# Load test report

## Controlled test performed

`python scripts/benchmark_api.py` performed a bounded local concurrency/spike experiment at 1, 10, 25, 50, and 100 simultaneous clients for a single idempotency key per case. Each case used a fresh tenant API key, synthetic invoice reference and stable request key. It checked HTTP statuses and queried PostgreSQL for invoice/job/key-claim counts. The maximum was 100 threads for one short burst; no sustained or public traffic was generated.

At concurrency 100: 100 requests, 100 expected 201 responses, 1 created invoice, 99 replays, 1 queued job, 1 durable idempotency claim, and 0 unexpected failures. Throughput was 70.42 responses/s and p95 1,184.93 ms in that one run. The report does not infer production capacity.

## Phase 10 local rerun (2026-12-10)

The same bounded script was rerun against `invoiceguard_test` after checking that both test URLs used `127.0.0.1`, and that the test schema was at migration `20261209_07`. It issued 1, 10, 25, 50 and 100 simultaneous requests per same-key case. All requests returned HTTP 201, with one invoice/job/idempotency claim and `n-1` replay responses at each concurrency. No unexpected failures occurred. The API simulator defines six tested failure cases: validation rejection, timeout before acceptance, timeout after acceptance, rate limiting, provider unavailability, and malformed response. Its duplicate-reference handling is defined but lacks a dedicated scenario test; see the [provider simulator](../mock_provider/main.py#L22) and [integration tests](../tests/test_provider_integration.py#L167).

| Same-key clients | Requests | Created / replayed | Mean ms | p95 ms | Throughput responses/s |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 / 0 | 96.19 | 96.19 | 10.40 |
| 10 | 10 | 1 / 9 | 360.65 | 373.06 | 25.45 |
| 25 | 25 | 1 / 24 | 460.60 | 565.97 | 42.57 |
| 50 | 50 | 1 / 49 | 860.16 | 1,041.31 | 38.26 |
| 100 | 100 | 1 / 99 | 1,306.86 | 1,938.65 | 43.32 |

At concurrency 100 the database contained exactly one invoice, one queued job and one durable idempotency claim; all 99 other requests replayed that result. A read-only post-run check found zero remaining `P8-*` invoices and `p8-*` idempotency keys. The one-run latency differs from the earlier Phase 8 snapshot; neither sample is a stable SLO or production capacity result.

## Workloads not run

- Locust is not installed in `.venv`; no long-duration ramp, mixed-workload, stress, spike recovery, or soak run was performed.
- No active multi-worker provider throughput, worker crash during real network I/O, database outage under load, or production provider was tested in Phase 8.
- Existing worker/provider reliability tests exercise leases, fencing, retry exhaustion and ambiguous response recovery; see `docs/TEST_REPORT.md`. Deterministic tests are not equivalent to OS-level chaos experiments.
- CPU, memory, DB connection count, and time-series queue backlog were not sampled in the API burst.

## Safety and repeatability

The script only accepts a distinct loopback PostgreSQL database whose database name ends in `_test`; its current run verified `invoiceguard_test`, migration `20261209_07`. It creates and deletes UUID/run-prefixed synthetic data and temporary test API keys. The post-run database check found zero remaining Phase 8 benchmark invoice and idempotency rows.
