# Testing, debugging and performance

## Current evidence

Latest Phase 10 validation refresh: 66 backend PostgreSQL tests passed in 43.40 s; 80% statement coverage (1,946 measured statements; 389 missed); 7 frontend tests passed in two files. Frontend typecheck, lint and build passed in the prior Phase 9 verification. A 100-request same-key local benchmark verified one invoice/job/idempotency claim and 99 replays. Full limitations and environment are in [TEST_REPORT.md](../docs/TEST_REPORT.md).

The Dec 10 rerun at 100 concurrent same-key clients measured 1,306.86 ms mean, 1,938.65 ms p95 and 43.32 responses/s; it produced one invoice/job/claim and 99 replays. It is one local burst, not a production capacity or SLO measurement.

## Interview answer: what does 80% coverage mean?

“It means the measured Python statements were executed by the test suite under coverage. It does not say 80% of requirements are correct, and it does not measure untested infrastructure. Worker coverage is 58% and provider submissions are 25%, so I would prioritize failure-path tests there. Coverage should guide investigation, not become a quality target by itself.”

Hinglish: coverage batata hai test code line tak pahucha, ye nahi ki assertion useful tha ya production me sab safe hai.

## Metrics defense

- **Latency** is elapsed time per request; report workload, host and client overhead.
- **p95** means 95% observations were at or below that value in that sample; small samples make tails noisy.
- **Throughput** is completed requests/jobs per second over the measured interval, not peak capacity.
- **Error rate** must distinguish expected conflicts/replays from unexpected failures.
- **Benchmark boundary:** single Windows developer host, loopback Uvicorn/PostgreSQL, synthetic same-key request. Do not describe it as a production load test.
