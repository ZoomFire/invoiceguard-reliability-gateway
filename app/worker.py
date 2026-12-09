"""Durable PostgreSQL queue worker for invoice submission and reconciliation."""

import argparse
import logging
import os
import random
import signal
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

import httpx
from sqlalchemy import Engine
from app.core.config import Settings, get_settings
from app.db.session import create_database_engine, create_session_factory
from app.providers.contracts import (
    EInvoiceProvider,
    InvoiceSubmission,
    ProviderError,
    ProviderProtocolError,
    ProviderResult,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.providers.mock_marmin import MockMarminProvider, create_http_client
from app.repositories.jobs import JobLease, SqlAlchemyJobRepository, StaleJobLeaseError
from app.repositories.webhooks import SqlAlchemyWebhookRepository

logger = logging.getLogger("invoiceguard.worker")


@dataclass(frozen=True)
class RetryPolicy:
    base_delay_seconds: float = 1.0
    max_delay_seconds: float = 30.0
    jitter_fraction: float = 0.2


def retry_delay_seconds(
    attempt: int,
    policy: RetryPolicy,
    *,
    jitter_sample: float = 0.5,
    retry_after_seconds: int | None = None,
) -> float:
    """Exponential bounded delay plus symmetric jitter; never blocks the worker."""
    exponent = max(0, attempt - 1)
    backoff = min(policy.max_delay_seconds, policy.base_delay_seconds * (2**exponent))
    jitter = max(0.0, min(1.0, jitter_sample)) * 2.0 - 1.0
    scheduled = min(policy.max_delay_seconds, max(0.0, backoff * (1.0 + policy.jitter_fraction * jitter)))
    if retry_after_seconds is not None:
        # Provider Retry-After is a minimum and can exceed the local exponential cap.
        scheduled = max(scheduled, float(max(0, retry_after_seconds)))
    return scheduled


class InvoiceWorker:
    def __init__(
        self,
        repository: SqlAlchemyJobRepository,
        provider: EInvoiceProvider,
        *,
        worker_id: str,
        policy: RetryPolicy | None = None,
        lease_seconds: int = 30,
        max_attempts: int = 5,
        rng: random.Random | None = None,
        webhook_repository: SqlAlchemyWebhookRepository | None = None,
    ) -> None:
        self._repository = repository
        self._provider = provider
        self.worker_id = worker_id
        self.policy = policy or RetryPolicy()
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts
        self._rng = rng or random.Random()
        self._webhook_repository = webhook_repository
        self._prefer_webhook = False

    def _delay(self, lease: JobLease, retry_after_seconds: int | None = None) -> float:
        return retry_delay_seconds(
            lease.attempt_count,
            self.policy,
            jitter_sample=self._rng.random(),
            retry_after_seconds=retry_after_seconds,
        )

    def run_once(self) -> bool:
        correlation_id = str(uuid4())
        if self._prefer_webhook and self._webhook_repository is not None:
            if self._webhook_repository.process_one():
                self._prefer_webhook = False
                self._repository.heartbeat(self.worker_id, "idle")
                return True
        self._prefer_webhook = False
        lease = self._repository.claim_next(
            self.worker_id,
            lease_seconds=self.lease_seconds,
            correlation_id=correlation_id,
        )
        if lease is None:
            if self._webhook_repository is not None and self._webhook_repository.process_one():
                self._repository.heartbeat(self.worker_id, "idle")
                return True
            self._repository.heartbeat(self.worker_id, "idle")
            return False
        self._repository.heartbeat(self.worker_id, "busy", lease.id)
        self._prefer_webhook = True
        started = perf_counter()
        try:
            if not self._repository.mark_external_started(lease, correlation_id=lease.correlation_id):
                return True
            if lease.job_type == "reconcile_submission":
                result = self._provider.get_status(
                    lease.external_reference,
                    correlation_id=lease.correlation_id,
                )
                self._handle_status_result(lease, result)
            else:
                scenario = lease.mock_scenario if lease.attempt_count == 1 else None
                submission = InvoiceSubmission(
                    external_reference=lease.external_reference,
                    invoice_id=lease.invoice_id,
                    reference_number=lease.reference_number,
                    currency=lease.currency,
                    total_amount=lease.total_amount,
                )
                result = self._provider.submit_invoice(
                    submission,
                    correlation_id=lease.correlation_id,
                    scenario=scenario,
                )
                self._handle_submit_result(lease, result)
            logger.info(
                "job execution finished",
                extra={
                    "worker_id": self.worker_id,
                    "job_id": lease.id,
                    "job_type": lease.job_type,
                    "attempt_count": lease.attempt_count,
                    "provider_status": result.status,
                    "duration_ms": round((perf_counter() - started) * 1000, 2),
                    "correlation_id": lease.correlation_id,
                },
            )
        except ProviderTimeout as exc:
            self._schedule_ambiguous(lease, "provider_timeout", str(exc))
        except ProviderProtocolError as exc:
            self._schedule_ambiguous(lease, "malformed_provider_response", str(exc))
        except ProviderUnavailable as exc:
            if exc.safe_to_retry:
                self._schedule_safe_retry(lease, "provider_unavailable", str(exc), exc.retry_after_seconds)
            else:
                self._schedule_ambiguous(lease, "provider_unavailable_ambiguous", str(exc))
        except ProviderError as exc:
            if exc.status_code == 422:
                rejected = ProviderResult(
                    self._provider.name, lease.external_reference, None,
                    "validation_failed", str(exc),
                )
                self._repository.complete(lease, rejected, correlation_id=lease.correlation_id)
            elif exc.safe_to_retry:
                self._schedule_safe_retry(lease, "provider_retryable_error", str(exc), exc.retry_after_seconds)
            else:
                self._schedule_ambiguous(lease, "provider_error_ambiguous", str(exc))
        finally:
            self._repository.heartbeat(self.worker_id, "idle")
        return True

    def _handle_submit_result(self, lease: JobLease, result: ProviderResult) -> None:
        if result.status in {"accepted", "rejected", "validation_failed"}:
            self._repository.complete(lease, result, correlation_id=lease.correlation_id)
        elif result.status == "pending":
            self._schedule_reconciliation(lease, "provider_pending", result.message or "Provider is still processing.", provider_status="pending")
        else:
            self._schedule_ambiguous(lease, "provider_outcome_uncertain", result.message or "Provider response requires reconciliation.")

    def _handle_status_result(self, lease: JobLease, result: ProviderResult) -> None:
        if result.status in {"accepted", "rejected", "validation_failed"}:
            self._repository.complete(lease, result, correlation_id=lease.correlation_id)
        elif result.status == "not_found" and self._provider.not_found_is_definitive:
            self._schedule_safe_retry(
                lease,
                "provider_definitive_not_found",
                "The mock provider contract guarantees a strongly consistent lookup; resubmission is safe.",
                None,
            )
        elif result.status == "pending":
            self._schedule_reconciliation(
                lease, "provider_still_pending", result.message or "Provider is still processing.",
                provider_status="pending",
            )
        else:
            self._schedule_reconciliation(
                lease, "provider_lookup_inconclusive", result.message or "Provider lookup did not resolve the outcome."
            )

    def _schedule_ambiguous(self, lease: JobLease, category: str, details: str) -> None:
        self._schedule_reconciliation(lease, category, details)

    def _schedule_reconciliation(
        self, lease: JobLease, category: str, details: str, *, provider_status: str | None = None
    ) -> None:
        self._repository.schedule(
            lease,
            job_type="reconcile_submission",
            delay_seconds=self._delay(lease),
            error_category=category,
            error_details=details,
            safe_to_retry=False,
            provider_status=provider_status,
            invoice_status_override="provider_pending" if provider_status == "pending" else None,
            now=datetime.now(timezone.utc),
            correlation_id=lease.correlation_id,
        )

    def _schedule_safe_retry(
        self, lease: JobLease, category: str, details: str, retry_after_seconds: int | None
    ) -> None:
        self._repository.schedule(
            lease,
            job_type="submit_invoice",
            delay_seconds=self._delay(lease, retry_after_seconds),
            error_category=category,
            error_details=details,
            safe_to_retry=True,
            provider_status=None,
            retry_after_seconds=retry_after_seconds,
            now=datetime.now(timezone.utc),
            correlation_id=lease.correlation_id,
        )

    def run_forever(self, stop_event: threading.Event, *, poll_interval_seconds: float = 0.25) -> None:
        self._repository.heartbeat(self.worker_id, "idle")
        logger.info("worker started", extra={"worker_id": self.worker_id})
        while not stop_event.is_set():
            try:
                did_work = self.run_once()
            except StaleJobLeaseError:
                logger.warning("stale worker result rejected", extra={"worker_id": self.worker_id})
                did_work = True
            except Exception:
                # An unexpected interruption leaves the lease durable; expiry recovery inspects execution_stage.
                logger.error("worker iteration failed; lease recovery will inspect persisted execution stage", extra={"worker_id": self.worker_id})
                did_work = True
            if not did_work:
                stop_event.wait(max(0.01, poll_interval_seconds))
        self._repository.heartbeat(self.worker_id, "stopping")
        logger.info("worker stopped", extra={"worker_id": self.worker_id})


def _worker_id() -> str:
    return f"{os.getenv('COMPUTERNAME', 'local')}-{os.getpid()}-{os.urandom(4).hex()}"


def build_worker(settings: Settings | None = None) -> tuple[InvoiceWorker, Engine, httpx.Client, SqlAlchemyJobRepository]:
    active_settings = settings or get_settings()
    if not active_settings.database_url:
        raise RuntimeError("DATABASE_URL is required to run the worker.")
    if active_settings.provider_mode != "mock":
        raise RuntimeError("This project has no live Marmin adapter; set PROVIDER_MODE=mock to run the local worker.")
    engine = create_database_engine(active_settings.database_url)
    session_factory = create_session_factory(engine)
    client = create_http_client(active_settings.mock_provider_base_url)
    provider = MockMarminProvider(client)
    repository = SqlAlchemyJobRepository(engine, session_factory)
    webhook_repository = SqlAlchemyWebhookRepository(engine, session_factory)
    worker = InvoiceWorker(
        repository,
        provider,
        worker_id=_worker_id(),
        policy=RetryPolicy(
            base_delay_seconds=active_settings.retry_base_delay_seconds,
            max_delay_seconds=active_settings.retry_max_delay_seconds,
            jitter_fraction=active_settings.retry_jitter_fraction,
        ),
        lease_seconds=active_settings.worker_lease_seconds,
        max_attempts=active_settings.worker_max_attempts,
        webhook_repository=webhook_repository,
    )
    return worker, engine, client, repository


def main() -> None:
    parser = argparse.ArgumentParser(description="InvoiceGuard durable PostgreSQL worker")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--once", action="store_true", help="process at most one currently eligible job and exit")
    modes.add_argument("--drain", action="store_true", help="process currently eligible jobs until the queue is empty")
    args = parser.parse_args()
    worker, engine, client, repository = build_worker()
    settings = get_settings()
    try:
        if args.once:
            worker.run_once()
        elif args.drain:
            while worker.run_once():
                pass
        else:
            stop = threading.Event()
            signal.signal(signal.SIGINT, lambda *_: stop.set())
            if hasattr(signal, "SIGTERM"):
                signal.signal(signal.SIGTERM, lambda *_: stop.set())
            worker.run_forever(stop, poll_interval_seconds=settings.worker_poll_interval_seconds)
    finally:
        try:
            repository.heartbeat(worker.worker_id, "stopping")
        finally:
            client.close()
            engine.dispose()


if __name__ == "__main__":
    main()
