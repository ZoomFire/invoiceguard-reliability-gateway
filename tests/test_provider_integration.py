"""Real loopback HTTP tests through a durable PostgreSQL worker queue."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import socket
from threading import Thread
import time
from uuid import uuid4

from fastapi.testclient import TestClient
import httpx
import pytest
import uvicorn

from app.main import create_app
from app.providers.contracts import ProviderResult
from app.providers.mock_marmin import MockMarminProvider, create_http_client, parse_retry_after
from app.providers.submissions import SqlAlchemyProviderSubmissionRepository
from app.repositories.jobs import SqlAlchemyJobRepository, StaleJobLeaseError
from app.schemas.invoice import InvoiceCreate
from app.worker import InvoiceWorker, RetryPolicy, retry_delay_seconds
from mock_provider.main import create_mock_app
from tests.conftest import DatabaseFixture
from tests.test_api import valid_invoice
from tests.conftest import auth_headers


@pytest.fixture
def mock_provider_url(tmp_path) -> Iterator[str]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(create_mock_app(tmp_path / "provider.sqlite3"), host="127.0.0.1", port=port, log_level="error")
    )
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.01)
    assert server.started
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


@pytest.fixture
def integration(database: DatabaseFixture, mock_provider_url: str) -> Iterator[tuple[TestClient, InvoiceWorker, SqlAlchemyJobRepository, str]]:
    http_client = create_http_client(mock_provider_url, timeout_seconds=0.2)
    provider = MockMarminProvider(http_client)
    jobs = SqlAlchemyJobRepository(database.engine, database.session_factory)
    submissions = SqlAlchemyProviderSubmissionRepository(database.engine, database.session_factory)
    worker = InvoiceWorker(
        jobs, provider, worker_id=f"test-worker-{uuid4()}",
        policy=RetryPolicy(base_delay_seconds=0, max_delay_seconds=0, jitter_fraction=0),
        lease_seconds=10, max_attempts=5,
    )
    try:
        with TestClient(create_app(
            repository=database.repository,
            provider=provider,
            submission_repository=submissions,
            job_repository=jobs,
        ), headers=auth_headers(database)) as client:
            yield client, worker, jobs, mock_provider_url
    finally:
        http_client.close()


def create_invoice(client: TestClient, reference: str, scenario: str | None = None, key: str | None = None) -> dict:
    headers = {"Idempotency-Key": key or f"worker-test-{uuid4()}"}
    if scenario:
        headers["X-Mock-Scenario"] = scenario
    response = client.post("/api/v1/invoices", json=valid_invoice(reference), headers=headers)
    assert response.status_code == 201
    return response.json()


def mock_stats(url: str) -> dict[str, int]:
    with httpx.Client(base_url=url) as client:
        return client.get("/v1/stats").json()


def test_retry_backoff_jitter_and_retry_after_formats() -> None:
    from email.utils import format_datetime

    from datetime import datetime, timezone

    policy = RetryPolicy(base_delay_seconds=1, max_delay_seconds=4, jitter_fraction=0.2)
    assert retry_delay_seconds(1, policy, jitter_sample=0) == pytest.approx(0.8)
    assert retry_delay_seconds(1, policy, jitter_sample=0.5) == pytest.approx(1.0)
    assert retry_delay_seconds(1, policy, jitter_sample=1) == pytest.approx(1.2)
    assert retry_delay_seconds(5, policy, jitter_sample=0.5) == pytest.approx(4.0)
    assert retry_delay_seconds(1, policy, retry_after_seconds=9) == pytest.approx(9.0)
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    assert parse_retry_after("3", now=now) == 3
    assert parse_retry_after(format_datetime(now.replace(second=5), usegmt=True), now=now) == 5
    assert parse_retry_after("not-a-date", now=now) is None
    assert parse_retry_after(format_datetime(now.replace(second=0), usegmt=True), now=now) == 0


def test_invoice_and_job_are_atomic_and_replay_does_not_add_work(integration) -> None:
    client, worker, jobs, mock_url = integration
    payload = valid_invoice("INV-WORKER-ATOMIC")
    key = "worker-atomic-replay"
    first = client.post("/api/v1/invoices", json=payload, headers={"Idempotency-Key": key})
    assert first.status_code == 201
    assert first.json()["processing_status"] == "queued"
    replay = client.post("/api/v1/invoices", json=payload, headers={"Idempotency-Key": key})
    assert replay.status_code == 201
    assert replay.headers["Idempotency-Replayed"] == "true"
    rows, total = jobs.list_jobs(0, 10)
    assert total == 1
    assert len(rows) == 1
    events, event_count = jobs.list_invoice_events(first.json()["id"], 0, 10)
    assert event_count == 1
    assert events[0].event_type == "invoice.queued"
    assert mock_stats(mock_url) == {"invoice_count": 0, "call_count": 0}
    assert worker.run_once()
    assert mock_stats(mock_url) == {"invoice_count": 1, "call_count": 1}
    assert jobs.get_job(rows[0].id).status == "completed"


def test_invoice_enqueue_failure_rolls_back_invoice_submission_job_and_idempotency(database, monkeypatch) -> None:
    jobs = SqlAlchemyJobRepository(database.engine, database.session_factory)

    def fail_enqueue(*args, **kwargs):
        raise RuntimeError("synthetic queue insert failure")

    monkeypatch.setattr(
        "app.repositories.invoices.SqlAlchemyInvoiceRepository._new_processing_job",
        staticmethod(fail_enqueue),
    )
    with pytest.raises(RuntimeError, match="synthetic queue insert failure"):
        database.repository.create_idempotent(
            InvoiceCreate.model_validate(valid_invoice("INV-ATOMIC-ROLLBACK")),
            "atomic-enqueue-failure", "atomic-rollback-fingerprint",
        )
    with jobs._session_factory() as session:
        from sqlalchemy import func, select
        from app.db.models import IdempotencyRecordModel, InvoiceModel, ProviderSubmissionModel
        assert session.scalar(select(func.count()).select_from(InvoiceModel).where(InvoiceModel.reference_number == "INV-ATOMIC-ROLLBACK")) == 0
        assert session.scalar(select(func.count()).select_from(ProviderSubmissionModel)) == 0
        assert session.scalar(select(func.count()).select_from(IdempotencyRecordModel).where(IdempotencyRecordModel.idempotency_key == "atomic-enqueue-failure")) == 0


def test_provider_submission_endpoint_acknowledges_queue_and_status_get_is_read_only(integration) -> None:
    client, worker, _, mock_url = integration
    invoice = create_invoice(client, "INV-ASYNC-ACK")
    acknowledged = client.post(f"/api/v1/invoices/{invoice['id']}/provider-submissions")
    assert acknowledged.status_code == 202
    assert acknowledged.json()["status"] == "queued"
    job_id = acknowledged.json()["job_id"]
    submission_id = acknowledged.json()["id"]
    assert client.get(f"/api/v1/provider-submissions/{submission_id}").json()["status"] == "queued"
    assert mock_stats(mock_url) == {"invoice_count": 0, "call_count": 0}
    assert worker.run_once()
    final = client.get(f"/api/v1/provider-submissions/{submission_id}")
    assert final.json()["status"] == "accepted"
    assert final.json()["job_id"] == job_id
    assert mock_stats(mock_url) == {"invoice_count": 1, "call_count": 1}


def test_timeout_after_acceptance_is_reconciled_without_second_post(integration) -> None:
    client, worker, jobs, mock_url = integration
    invoice = create_invoice(client, "INV-TIMEOUT-AFTER", "after_accept_timeout")
    job = jobs.get_job_for_invoice(invoice["id"])
    assert worker.run_once()
    uncertain = jobs.get_job(job.id)
    assert uncertain.status == "retry_scheduled"
    assert uncertain.job_type == "reconcile_submission"
    assert client.get(f"/api/v1/invoices/{invoice['id']}").json()["processing_status"] == "submission_uncertain"
    assert mock_stats(mock_url) == {"invoice_count": 1, "call_count": 1}
    assert worker.run_once()
    accepted = jobs.get_job(job.id)
    assert accepted.status == "completed"
    assert client.get(f"/api/v1/invoices/{invoice['id']}").json()["processing_status"] == "accepted"
    assert mock_stats(mock_url) == {"invoice_count": 1, "call_count": 2}


def test_timeout_before_acceptance_reconciles_then_safely_retries_mock_contract(integration) -> None:
    client, worker, jobs, mock_url = integration
    invoice = create_invoice(client, "INV-TIMEOUT-BEFORE", "before_accept_timeout")
    job = jobs.get_job_for_invoice(invoice["id"])
    assert worker.run_once()
    assert jobs.get_job(job.id).job_type == "reconcile_submission"
    assert worker.run_once()
    not_found = jobs.get_job(job.id)
    assert not_found.status == "retry_scheduled"
    assert not_found.job_type == "submit_invoice"
    assert not_found.safe_to_retry is True
    assert mock_stats(mock_url) == {"invoice_count": 0, "call_count": 2}
    assert worker.run_once()
    assert jobs.get_job(job.id).status == "completed"
    assert mock_stats(mock_url) == {"invoice_count": 1, "call_count": 3}


def test_malformed_response_reconciles_provider_acceptance(integration) -> None:
    client, worker, jobs, mock_url = integration
    invoice = create_invoice(client, "INV-MALFORMED-RESPONSE", "malformed")
    job = jobs.get_job_for_invoice(invoice["id"])
    assert worker.run_once()
    assert jobs.get_job(job.id).job_type == "reconcile_submission"
    assert worker.run_once()
    assert jobs.get_job(job.id).status == "completed"
    assert mock_stats(mock_url) == {"invoice_count": 1, "call_count": 2}


@pytest.mark.parametrize("scenario", ["validation", "rate_limit", "unavailable"])
def test_provider_failure_scenarios_follow_classified_policies(integration, scenario: str) -> None:
    client, worker, jobs, mock_url = integration
    invoice = create_invoice(client, f"INV-{scenario.upper()}", scenario)
    job = jobs.get_job_for_invoice(invoice["id"])
    before = datetime.now(timezone.utc)
    assert worker.run_once()
    current = jobs.get_job(job.id)
    if scenario == "validation":
        assert current.status == "completed"
        assert current.last_provider_status == "validation_failed"
        assert client.get(f"/api/v1/invoices/{invoice['id']}").json()["processing_status"] == "rejected"
        assert mock_stats(mock_url)["invoice_count"] == 0
    elif scenario == "rate_limit":
        assert current.status == "retry_scheduled"
        assert current.job_type == "submit_invoice"
        submission = jobs.get_provider_submission_for_invoice(invoice["id"])
        assert submission.retry_after_seconds == 3
        assert current.scheduled_at >= before + timedelta(seconds=2.9)
        assert mock_stats(mock_url)["invoice_count"] == 0
    else:
        assert current.status == "retry_scheduled"
        assert current.safe_to_retry is True
        assert current.job_type == "submit_invoice"
        assert mock_stats(mock_url)["invoice_count"] == 0
        assert worker.run_once()
        assert jobs.get_job(job.id).status == "completed"
        assert mock_stats(mock_url)["invoice_count"] == 1


def test_two_workers_cannot_claim_the_same_job(database: DatabaseFixture) -> None:
    from app.repositories.jobs import SqlAlchemyJobRepository

    database.repository.create_idempotent(
        InvoiceCreate.model_validate(valid_invoice("INV-CONCURRENT-WORKERS")), "worker-claim-key", "claim-fingerprint"
    )
    first = SqlAlchemyJobRepository(database.engine, database.session_factory)
    second = SqlAlchemyJobRepository(database.engine, database.session_factory)
    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(lambda args: args[0].claim_next(args[1]), [(first, "worker-a"), (second, "worker-b")]))
    claimed = [claim for claim in claims if claim is not None]
    assert len(claimed) == 1
    assert claimed[0].fencing_token == 1


def test_expired_lease_after_external_start_is_fenced_and_reclaimed_as_reconciliation(database: DatabaseFixture) -> None:
    from app.repositories.jobs import SqlAlchemyJobRepository

    database.repository.create_idempotent(
        InvoiceCreate.model_validate(valid_invoice("INV-FENCED-WORKER")), "worker-fence-key", "fence-fingerprint"
    )
    jobs = SqlAlchemyJobRepository(database.engine, database.session_factory)
    original = jobs.claim_next("worker-old", lease_seconds=1)
    assert original is not None
    jobs.mark_external_started(original)
    assert original.lease_expires_at is not None
    recovery_time = original.lease_expires_at + timedelta(seconds=1)
    recovered = jobs.claim_next("worker-new", now=recovery_time, lease_seconds=10)
    assert recovered is not None
    assert recovered.id == original.id
    assert recovered.job_type == "reconcile_submission"
    assert recovered.fencing_token == original.fencing_token + 1
    with pytest.raises(StaleJobLeaseError):
        jobs.complete(
            original,
            ProviderResult("mock_marmin", original.external_reference, "old", "accepted"),
            now=recovery_time + timedelta(seconds=1),
        )


def test_expired_lease_before_external_io_requeues_submission(database: DatabaseFixture) -> None:
    from app.repositories.jobs import SqlAlchemyJobRepository

    database.repository.create_idempotent(
        InvoiceCreate.model_validate(valid_invoice("INV-LEASE-BEFORE-IO")), "worker-before-io-key", "before-io-fingerprint"
    )
    jobs = SqlAlchemyJobRepository(database.engine, database.session_factory)
    first = jobs.claim_next("worker-before", lease_seconds=1)
    assert first is not None and first.lease_expires_at is not None
    before_recovery = jobs.get_job(first.id)
    assert before_recovery is not None
    assert before_recovery.max_attempts == 5
    assert before_recovery.attempt_count == 1
    recovered = jobs.claim_next("worker-after", now=first.lease_expires_at + timedelta(seconds=1))
    assert recovered is not None
    assert recovered.job_type == "submit_invoice"
    assert recovered.fencing_token == 2


def test_ambiguous_failures_exhaust_to_manual_review_and_operator_can_only_reconcile(integration) -> None:
    client, _, jobs, _ = integration
    invoice = create_invoice(client, "INV-MANUAL-REVIEW")
    row = jobs.get_job_for_invoice(invoice["id"])
    with jobs._session_factory.begin() as session:
        from app.db.models import ProcessingJobModel
        actual = session.get(ProcessingJobModel, row.id)
        assert actual is not None
        actual.max_attempts = 2
    lease = jobs.claim_next("manual-test-worker")
    assert lease is not None
    jobs.mark_external_started(lease)
    jobs.schedule(
        lease, job_type="reconcile_submission", delay_seconds=0,
        error_category="ambiguous_test", error_details="Synthetic ambiguous outcome.",
        safe_to_retry=False,
    )
    second = jobs.claim_next("manual-test-worker")
    assert second is not None
    jobs.mark_external_started(second)
    manual = jobs.schedule(
        second, job_type="reconcile_submission", delay_seconds=0,
        error_category="status_unavailable", error_details="Mock lookup unavailable.",
        safe_to_retry=False,
    )
    assert manual.status == "manual_review"
    rejected_action = client.post(f"/api/v1/invoices/{invoice['id']}/retry", json={"action": "retry"})
    assert rejected_action.status_code == 409
    allowed_action = client.post(f"/api/v1/invoices/{invoice['id']}/retry", json={"action": "reconcile"})
    assert allowed_action.status_code == 202
    assert allowed_action.json()["status"] == "pending"
    assert allowed_action.json()["job_type"] == "reconcile_submission"


def test_safe_retry_exhaustion_dead_letters_and_manual_retry_is_state_checked(integration) -> None:
    client, _, jobs, _ = integration
    invoice = create_invoice(client, "INV-DEAD-LETTER")
    row = jobs.get_job_for_invoice(invoice["id"])
    with jobs._session_factory.begin() as session:
        from app.db.models import ProcessingJobModel
        actual = session.get(ProcessingJobModel, row.id)
        assert actual is not None
        actual.max_attempts = 1
    lease = jobs.claim_next("safe-retry-worker")
    assert lease is not None
    jobs.mark_external_started(lease)
    failed = jobs.schedule(
        lease, job_type="submit_invoice", delay_seconds=0,
        error_category="explicit_503", error_details="Mock returned pre-acceptance 503.",
        safe_to_retry=True,
    )
    assert failed.status == "dead_lettered"
    manual_retry = client.post(f"/api/v1/invoices/{invoice['id']}/retry", json={"action": "retry"})
    assert manual_retry.status_code == 202
    assert manual_retry.json()["attempt_count"] == 1
    assert manual_retry.json()["max_attempts"] == 2
