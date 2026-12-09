"""Small bounded local throughput comparison for one versus two worker processes."""

import json
from datetime import datetime
from math import ceil
from pathlib import Path
import subprocess
import sys
from time import sleep
from time import perf_counter
from uuid import uuid4

import httpx


API = "http://127.0.0.1:8000"
MOCK = "http://127.0.0.1:8010"
BATCH_SIZE = 10


def enqueue_batch(client: httpx.Client, worker_count: int, template: dict[str, object]) -> list[str]:
    job_invoice_ids = []
    for _ in range(BATCH_SIZE):
        invoice = dict(template)
        key = f"phase5-bench-{uuid4().hex}"
        invoice["reference_number"] = f"INV-PHASE5-BENCH-{worker_count}-{key[-8:]}"
        for attempt in range(2):
            try:
                response = client.post(
                    "/api/v1/invoices", headers={"Idempotency-Key": key}, json=invoice,
                )
                break
            except httpx.TransportError:
                if attempt == 1:
                    raise
                # Reuse the same key/body: the first response may have been lost after commit.
                sleep(0.2)
        response.raise_for_status()
        job_invoice_ids.append(response.json()["id"])
    return job_invoice_ids


def measure(worker_count: int, template: dict[str, object]) -> dict[str, int | float]:
    with httpx.Client(base_url=API, timeout=10) as client, httpx.Client(base_url=MOCK, timeout=10) as mock:
        invoice_ids = enqueue_batch(client, worker_count, template)
        before = mock.get("/v1/stats").json()
        log_dir = Path(".local")
        log_dir.mkdir(exist_ok=True)
        output_handles = [
            (log_dir / f"worker-benchmark-{worker_count}-{index}.out").open("w", encoding="utf-8")
            for index in range(worker_count)
        ]
        error_handles = [
            (log_dir / f"worker-benchmark-{worker_count}-{index}.err").open("w", encoding="utf-8")
            for index in range(worker_count)
        ]
        processes: list[subprocess.Popen[bytes]] = []
        started = perf_counter()
        try:
            for stdout, stderr in zip(output_handles, error_handles, strict=True):
                processes.append(subprocess.Popen(
                    [sys.executable, "-m", "app.worker", "--drain"],
                    stdout=stdout,
                    stderr=stderr,
                ))
            return_codes = [process.wait(timeout=60) for process in processes]
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.wait()
            for handle in output_handles + error_handles:
                handle.close()
        elapsed = perf_counter() - started
        if any(code != 0 for code in return_codes):
            raise RuntimeError(f"A worker process exited unsuccessfully: {return_codes}")

        completed = client.get("/api/v1/jobs", params={"status": "completed", "page_size": 100})
        completed.raise_for_status()
        target_jobs = [
            job for job in completed.json()["items"] if job["invoice_id"] in set(invoice_ids)
        ]
        durations_ms = sorted(
            (datetime.fromisoformat(job["completed_at"]) - datetime.fromisoformat(job["created_at"])).total_seconds() * 1000
            for job in target_jobs
        )
        after = mock.get("/v1/stats").json()
        if len(target_jobs) != BATCH_SIZE or after["invoice_count"] - before["invoice_count"] != BATCH_SIZE:
            raise RuntimeError("Batch did not complete exactly ten unique mock provider invoices.")
        p50 = durations_ms[ceil(0.50 * len(durations_ms)) - 1]
        p95 = durations_ms[ceil(0.95 * len(durations_ms)) - 1]
        return {
            "worker_processes": worker_count,
            "jobs_completed": len(target_jobs),
            "wall_seconds": round(elapsed, 3),
            "jobs_per_second": round(len(target_jobs) / elapsed, 2),
            "end_to_end_p50_ms": round(p50, 2),
            "end_to_end_p95_ms": round(p95, 2),
            "provider_invoice_records": after["invoice_count"] - before["invoice_count"],
            "provider_http_calls": after["call_count"] - before["call_count"],
        }


def main() -> None:
    template = json.loads(Path("examples/invoice.json").read_text(encoding="utf-8"))
    with httpx.Client(timeout=5) as client:
        for url in (f"{API}/ready", f"{MOCK}/health"):
            response = client.get(url)
            response.raise_for_status()
    results = [measure(count, template) for count in (1, 2)]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
