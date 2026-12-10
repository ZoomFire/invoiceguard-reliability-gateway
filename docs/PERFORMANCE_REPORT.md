# Performance report

## Method

First Phase 8 measurements use `scripts/benchmark_api.py`, which starts the real FastAPI application on an ephemeral loopback socket, sets `APP_ENV=test`, and binds the app to PostgreSQL `invoiceguard_test`. It measures 30 sequential requests for health and authenticated invoice listing, then same-key POST bursts at 1/10/25/50/100 concurrent clients. The script records per-request wall latency and throughput; it verifies persisted invoices, jobs, and idempotency claims before cleaning only run-specific synthetic data.

Environment: Windows 11 Home build 26300, Python 3.15.2, Node 26.14.0, 16 GB RAM, local PostgreSQL 18.7. API and PostgreSQL are on the same laptop and loopback. Exact hardware CPU model is not included in this run's log; CPU utilization and memory/RSS were not sampled.

## Results

See [baseline report](BASELINE_REPORT.md) for the full table. The largest tested workload was 100 simultaneous same-key requests: 100/100 HTTP 201, 1 committed invoice, 1 queued job, 1 idempotency claim, and 99 replays; observed mean 799.41 ms, p50 801.60 ms, p95 1,184.93 ms, p99 1,187.59 ms, 70.42 completed responses/s.

Thirty sequential `GET /health` requests averaged 3.66 ms with p95 3.45 ms; authenticated paginated invoice-list requests averaged 13.11 ms with p95 14.38 ms. Small sample p99 values have high variance and are descriptive only.

## Interpretation and limits

- Average describes central tendency; p95 means 95% of measured requests finished at or below that value. A long tail can harm some users even when average latency looks acceptable.
- This is a single local run, without repeated trials or production network/database separation. It is a baseline observation, not an SLO or capacity rating.
- Same-key concurrency verifies idempotent replay correctness and request latency, not sustained distinct-invoice throughput.
- No same-condition before/after API optimization was justified, so no backend speedup is claimed.
- Earlier worker comparison in `docs/TEST_REPORT.md` is a historical, separate small-batch experiment (two workers were slower in that run). It is not comparable to this API benchmark.
- UI route chunking, Lighthouse, real-user field metrics, LCP/INP/CLS and browser network waterfall were not measured.
