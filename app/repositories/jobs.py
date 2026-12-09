"""PostgreSQL queue repository: short claim transactions, leases, and audit history."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal, cast
from uuid import UUID, uuid4

from sqlalchemy import Engine, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ConflictError, DatabaseUnavailableError
from app.db.models import (
    DEFAULT_TENANT_ID,
    AuditEventModel,
    InvoiceModel,
    ProcessingJobModel,
    ProviderSubmissionModel,
    WorkerHeartbeatModel,
)
from app.providers.contracts import ProviderResult

JobStatus = Literal["pending", "processing", "retry_scheduled", "completed", "dead_lettered", "manual_review"]
JobType = Literal["submit_invoice", "reconcile_submission"]
InvoiceProcessingStatus = Literal[
    "received", "queued", "processing", "provider_pending", "retry_scheduled",
    "submission_uncertain", "reconciling", "accepted", "rejected", "failed", "manual_review",
]


class StaleJobLeaseError(Exception):
    """A worker attempted to persist with a lease that is no longer current."""


class JobNotFoundError(Exception):
    pass


@dataclass(frozen=True)
class JobRecord:
    id: str
    invoice_id: str
    tenant_id: str
    job_type: JobType
    status: JobStatus
    attempt_count: int
    max_attempts: int
    scheduled_at: datetime
    lease_expires_at: datetime | None
    worker_id: str | None
    claim_token: str | None
    fencing_token: int
    execution_stage: str
    last_error_category: str | None
    last_error_details: str | None
    last_provider_status: str | None
    safe_to_retry: bool
    recovery_count: int
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None


@dataclass(frozen=True)
class JobLease:
    id: str
    invoice_id: str
    provider_submission_id: str
    external_reference: str
    correlation_id: str
    reference_number: str
    currency: str
    total_amount: str
    job_type: JobType
    attempt_count: int
    max_attempts: int
    worker_id: str
    claim_token: str
    fencing_token: int
    lease_expires_at: datetime
    mock_scenario: str | None


@dataclass(frozen=True)
class AuditEventRecord:
    id: str
    invoice_id: str
    job_id: str | None
    event_type: str
    from_state: str | None
    to_state: str | None
    actor_type: str
    actor_id: str | None
    correlation_id: str
    occurred_at: datetime
    details: dict[str, object]


@dataclass(frozen=True)
class WorkerRecord:
    worker_id: str
    status: str
    active_job_id: str | None
    started_at: datetime
    last_seen_at: datetime


class SqlAlchemyJobRepository:
    def __init__(self, engine: Engine, session_factory: sessionmaker[Session]) -> None:
        self._engine = engine
        self._session_factory = session_factory

    @staticmethod
    def _record(row: ProcessingJobModel) -> JobRecord:
        return JobRecord(
            id=str(row.id), invoice_id=str(row.invoice_id), tenant_id=str(row.tenant_id),
            job_type=cast(JobType, row.job_type), status=cast(JobStatus, row.status), attempt_count=row.attempt_count,
            max_attempts=row.max_attempts, scheduled_at=row.scheduled_at,
            lease_expires_at=row.lease_expires_at, worker_id=row.worker_id,
            claim_token=str(row.claim_token) if row.claim_token else None,
            fencing_token=row.fencing_token, execution_stage=row.execution_stage,
            last_error_category=row.last_error_category, last_error_details=row.last_error_details,
            last_provider_status=row.last_provider_status, safe_to_retry=row.safe_to_retry,
            recovery_count=row.recovery_count, created_at=row.created_at, updated_at=row.updated_at,
            completed_at=row.completed_at,
        )

    @staticmethod
    def _event(row: AuditEventModel) -> AuditEventRecord:
        return AuditEventRecord(
            id=str(row.id), invoice_id=str(row.invoice_id), job_id=str(row.job_id) if row.job_id else None,
            event_type=row.event_type, from_state=row.from_state, to_state=row.to_state,
            actor_type=row.actor_type, actor_id=row.actor_id, correlation_id=row.correlation_id,
            occurred_at=row.occurred_at, details=row.details,
        )

    @staticmethod
    def _worker(row: WorkerHeartbeatModel) -> WorkerRecord:
        return WorkerRecord(
            worker_id=row.worker_id, status=row.status,
            active_job_id=str(row.active_job_id) if row.active_job_id else None,
            started_at=row.started_at, last_seen_at=row.last_seen_at,
        )

    @staticmethod
    def _audit(
        *, invoice_id: UUID, tenant_id: UUID, job_id: UUID | None, event_type: str,
        from_state: str | None, to_state: str | None, actor_type: str,
        actor_id: str | None, correlation_id: str, details: dict[str, object] | None = None,
    ) -> AuditEventModel:
        return AuditEventModel(
            tenant_id=tenant_id, invoice_id=invoice_id, job_id=job_id,
            event_type=event_type, from_state=from_state, to_state=to_state,
            actor_type=actor_type, actor_id=actor_id, correlation_id=correlation_id,
            details=details or {},
        )

    def list_jobs(
        self, offset: int, limit: int, *, status_filter: str | None = None, failed_only: bool = False,
        tenant_id: UUID = DEFAULT_TENANT_ID,
    ) -> tuple[list[JobRecord], int]:
        try:
            with self._session_factory() as session:
                statement = select(ProcessingJobModel).where(ProcessingJobModel.tenant_id == tenant_id)
                if failed_only:
                    statement = statement.where(ProcessingJobModel.status.in_(["dead_lettered", "manual_review"]))
                elif status_filter:
                    statement = statement.where(ProcessingJobModel.status == status_filter)
                total = session.scalar(select(func.count()).select_from(statement.subquery())) or 0
                rows = session.scalars(
                    statement.order_by(ProcessingJobModel.created_at.desc(), ProcessingJobModel.id)
                    .offset(offset).limit(limit)
                ).all()
                return [self._record(row) for row in rows], total
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def get_job(self, job_id: str, tenant_id: UUID = DEFAULT_TENANT_ID) -> JobRecord | None:
        try:
            parsed = UUID(job_id)
        except ValueError:
            return None
        try:
            with self._session_factory() as session:
                row = session.scalar(select(ProcessingJobModel).where(
                    ProcessingJobModel.id == parsed,
                    ProcessingJobModel.tenant_id == tenant_id,
                ))
                return self._record(row) if row else None
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def get_job_for_invoice(self, invoice_id: str, tenant_id: UUID = DEFAULT_TENANT_ID) -> JobRecord | None:
        try:
            parsed = UUID(invoice_id)
        except ValueError:
            return None
        try:
            with self._session_factory() as session:
                row = session.scalar(select(ProcessingJobModel).where(
                    ProcessingJobModel.invoice_id == parsed,
                    ProcessingJobModel.tenant_id == tenant_id,
                ).order_by(ProcessingJobModel.created_at.desc()).limit(1))
                return self._record(row) if row else None
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def list_invoice_events(self, invoice_id: str, offset: int, limit: int, tenant_id: UUID = DEFAULT_TENANT_ID) -> tuple[list[AuditEventRecord], int]:
        try:
            parsed = UUID(invoice_id)
        except ValueError:
            return [], 0
        try:
            with self._session_factory() as session:
                invoice_exists = session.scalar(select(InvoiceModel.id).where(
                    InvoiceModel.id == parsed, InvoiceModel.tenant_id == tenant_id
                ))
                if invoice_exists is None:
                    return [], 0
                statement = select(AuditEventModel).where(
                    AuditEventModel.invoice_id == parsed,
                    AuditEventModel.tenant_id == tenant_id,
                )
                total = session.scalar(select(func.count()).select_from(statement.subquery())) or 0
                rows = session.scalars(statement.order_by(AuditEventModel.occurred_at, AuditEventModel.id).offset(offset).limit(limit)).all()
                return [self._event(row) for row in rows], total
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def get_provider_submission(self, submission_id: str, tenant_id: UUID = DEFAULT_TENANT_ID):
        try:
            parsed = UUID(submission_id)
        except ValueError:
            return None
        try:
            with self._session_factory() as session:
                return session.scalar(select(ProviderSubmissionModel).join(
                    InvoiceModel, ProviderSubmissionModel.invoice_id == InvoiceModel.id
                ).where(
                    ProviderSubmissionModel.id == parsed,
                    InvoiceModel.tenant_id == tenant_id,
                ))
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def get_provider_submission_for_invoice(self, invoice_id: str, tenant_id: UUID = DEFAULT_TENANT_ID):
        try:
            parsed = UUID(invoice_id)
        except ValueError:
            return None
        try:
            with self._session_factory() as session:
                return session.scalar(select(ProviderSubmissionModel).join(
                    InvoiceModel, ProviderSubmissionModel.invoice_id == InvoiceModel.id
                ).where(
                    ProviderSubmissionModel.invoice_id == parsed,
                    InvoiceModel.tenant_id == tenant_id,
                ))
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def _lease_is_current(self, session: Session, lease: JobLease, now: datetime) -> tuple[ProcessingJobModel, InvoiceModel, ProviderSubmissionModel]:
        job = session.scalar(select(ProcessingJobModel).where(
            ProcessingJobModel.id == UUID(lease.id),
        ).with_for_update())
        if (
            job is None or job.status != "processing" or job.worker_id != lease.worker_id
            or job.claim_token != UUID(lease.claim_token) or job.fencing_token != lease.fencing_token
            or job.lease_expires_at is None or job.lease_expires_at <= now
        ):
            raise StaleJobLeaseError("The job lease expired or was superseded; this worker cannot commit its result.")
        invoice = session.get(InvoiceModel, job.invoice_id)
        submission = session.get(ProviderSubmissionModel, job.provider_submission_id)
        if invoice is None or submission is None:
            raise RuntimeError("Claimed job is missing its invoice or provider submission.")
        return job, invoice, submission

    @staticmethod
    def _clear_lease(job: ProcessingJobModel) -> None:
        job.lease_expires_at = None
        job.worker_id = None
        job.claim_token = None
        job.execution_stage = "not_started"

    def _recover_expired(self, session: Session, now: datetime, correlation_id: str) -> None:
        expired = session.scalars(
            select(ProcessingJobModel)
            .where(
                ProcessingJobModel.status == "processing",
                ProcessingJobModel.lease_expires_at <= now,
            )
            .order_by(ProcessingJobModel.lease_expires_at)
            .limit(100)
            .with_for_update(skip_locked=True)
        ).all()
        for job in expired:
            invoice = session.get(InvoiceModel, job.invoice_id)
            submission = session.get(ProviderSubmissionModel, job.provider_submission_id)
            if invoice is None or submission is None:
                continue
            prior = invoice.processing_status
            if prior in {"accepted", "rejected"}:
                job.status = "completed"
                job.completed_at = now
                job.last_error_category = None
                job.last_error_details = None
                self._clear_lease(job)
                session.add(self._audit(
                    invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                    event_type="job.lease_recovered_after_terminal", from_state=prior, to_state=prior,
                    actor_type="worker", actor_id="lease-recovery", correlation_id=correlation_id,
                    details={"job_status": "completed", "terminal_state_preserved": True},
                ))
                continue
            external_started = job.execution_stage == "external_started"
            if job.attempt_count >= job.max_attempts:
                review_required = external_started or job.job_type == "reconcile_submission"
                job.status = "manual_review" if review_required else "dead_lettered"
                invoice.processing_status = "manual_review" if review_required else "failed"
                submission.status = "uncertain" if review_required else "queued"
                job.last_error_category = "lease_expired_after_external_start" if review_required else "lease_expired_before_external_start"
                job.last_error_details = "Worker lease expired; external outcome requires review." if review_required else "Worker lease expired before provider I/O."
                job.safe_to_retry = not review_required
                job.completed_at = None
                event_type = "job.manual_review" if review_required else "job.dead_lettered"
            else:
                if external_started:
                    job.job_type = "reconcile_submission"
                    invoice.processing_status = "submission_uncertain"
                    submission.status = "uncertain"
                else:
                    invoice.processing_status = "reconciling" if job.job_type == "reconcile_submission" else "queued"
                job.status = "pending"
                job.scheduled_at = now
                job.last_error_category = "lease_expired_after_external_start" if external_started else "lease_expired_before_external_start"
                job.last_error_details = "Worker lease expired; recovery scheduled from the recorded execution stage."
                job.safe_to_retry = not external_started
                event_type = "job.lease_recovered"
            prior_job_status = "processing"
            self._clear_lease(job)
            session.add(self._audit(
                invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                event_type=event_type, from_state=prior, to_state=invoice.processing_status,
                actor_type="worker", actor_id="lease-recovery", correlation_id=correlation_id,
                details={"previous_job_status": prior_job_status, "job_status": job.status, "recovered_after_external_start": external_started},
            ))

    def claim_next(
        self, worker_id: str, *, now: datetime | None = None, lease_seconds: int = 30,
        correlation_id: str | None = None,
    ) -> JobLease | None:
        observed_at = now or datetime.now(timezone.utc)
        correlation = correlation_id or str(uuid4())
        try:
            # Commit expired-lease transitions before selecting an eligible row.
            # This makes recovered work visible to this and every other claimant
            # under PostgreSQL READ COMMITTED while retaining SKIP LOCKED safety.
            with self._session_factory.begin() as recovery_session:
                self._recover_expired(recovery_session, observed_at, correlation)
            with self._session_factory.begin() as session:
                job = session.scalar(
                    select(ProcessingJobModel)
                    .where(
                        ProcessingJobModel.status.in_(["pending", "retry_scheduled"]),
                        ProcessingJobModel.scheduled_at <= observed_at,
                        ProcessingJobModel.attempt_count < ProcessingJobModel.max_attempts,
                    )
                    .order_by(ProcessingJobModel.scheduled_at, ProcessingJobModel.created_at, ProcessingJobModel.id)
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
                if job is None:
                    return None
                invoice = session.get(InvoiceModel, job.invoice_id)
                submission = session.get(ProviderSubmissionModel, job.provider_submission_id)
                if invoice is None or submission is None:
                    raise RuntimeError("Eligible job is missing its invoice or provider submission.")
                prior_state = invoice.processing_status
                if prior_state in {"accepted", "rejected"}:
                    job.status = "completed"
                    job.completed_at = observed_at
                    job.last_error_category = "superseded_by_terminal_provider_event"
                    job.last_error_details = "A terminal provider event arrived before this job was claimed."
                    session.add(self._audit(
                        invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                        event_type="job.superseded_by_terminal_event", from_state=prior_state, to_state=prior_state,
                        actor_type="worker", actor_id=worker_id, correlation_id=correlation,
                        details={"job_status": "completed", "external_submission_skipped": True},
                    ))
                    return None
                token = uuid4()
                job.status = "processing"
                job.attempt_count += 1
                job.fencing_token += 1
                job.claim_token = token
                job.worker_id = worker_id
                job.lease_expires_at = observed_at + timedelta(seconds=lease_seconds)
                job.execution_stage = "claimed"
                invoice.processing_status = "reconciling" if job.job_type == "reconcile_submission" else "processing"
                session.add(self._audit(
                    invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                    event_type="job.claimed", from_state=prior_state, to_state=invoice.processing_status,
                    actor_type="worker", actor_id=worker_id, correlation_id=correlation,
                    details={"job_type": job.job_type, "attempt_count": job.attempt_count, "fencing_token": job.fencing_token},
                ))
                lease_expires_at = job.lease_expires_at
                if lease_expires_at is None:
                    raise RuntimeError("A claimed job did not receive its lease expiry.")
                lease = JobLease(
                    id=str(job.id), invoice_id=str(invoice.id), provider_submission_id=str(submission.id),
                    external_reference=submission.external_reference, correlation_id=submission.correlation_id,
                    reference_number=invoice.reference_number,
                    currency=invoice.currency, total_amount=str(invoice.total_amount), job_type=cast(JobType, job.job_type),
                    attempt_count=job.attempt_count, max_attempts=job.max_attempts, worker_id=worker_id,
                    claim_token=str(token), fencing_token=job.fencing_token,
                    lease_expires_at=lease_expires_at, mock_scenario=job.mock_scenario,
                )
                return lease
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def mark_external_started(self, lease: JobLease, *, now: datetime | None = None, correlation_id: str | None = None) -> bool:
        observed_at = now or datetime.now(timezone.utc)
        try:
            with self._session_factory.begin() as session:
                job, invoice, submission = self._lease_is_current(session, lease, observed_at)
                if invoice.processing_status in {"accepted", "rejected"}:
                    prior_state = invoice.processing_status
                    job.status = "completed"
                    job.completed_at = observed_at
                    job.last_error_category = "external_submission_skipped_after_terminal_event"
                    job.last_error_details = "A confirmed provider event arrived before external I/O began."
                    self._clear_lease(job)
                    session.add(self._audit(
                        invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                        event_type="job.external_submission_skipped", from_state=prior_state, to_state=prior_state,
                        actor_type="worker", actor_id=lease.worker_id,
                        correlation_id=correlation_id or str(uuid4()),
                        details={"job_status": "completed", "external_submission_skipped": True},
                    ))
                    return False
                job.execution_stage = "external_started"
                submission.status = "submitting" if job.job_type == "submit_invoice" else "uncertain"
                session.add(self._audit(
                    invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                    event_type="job.external_started", from_state="claimed", to_state="external_started",
                    actor_type="worker", actor_id=lease.worker_id,
                    correlation_id=correlation_id or str(uuid4()),
                    details={"job_type": job.job_type, "fencing_token": job.fencing_token},
                ))
                return True
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def complete(
        self, lease: JobLease, result: ProviderResult, *, now: datetime | None = None,
        correlation_id: str | None = None,
    ) -> JobRecord:
        observed_at = now or datetime.now(timezone.utc)
        state = "accepted" if result.status == "accepted" else "rejected"
        terminal_submission_status = result.status if result.status in {"accepted", "rejected", "validation_failed"} else "uncertain"
        event_type = "invoice.accepted" if state == "accepted" else "invoice.rejected"
        try:
            with self._session_factory.begin() as session:
                job, invoice, submission = self._lease_is_current(session, lease, observed_at)
                prior_state = invoice.processing_status
                if prior_state in {"accepted", "rejected"} and prior_state != state:
                    job.status = "completed"
                    job.completed_at = observed_at
                    job.last_error_category = "provider_result_conflicts_with_terminal_state"
                    job.last_error_details = "A later local operation had already confirmed the terminal invoice state."
                    self._clear_lease(job)
                    session.add(self._audit(
                        invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                        event_type="job.terminal_result_ignored", from_state=prior_state, to_state=prior_state,
                        actor_type="worker", actor_id=lease.worker_id,
                        correlation_id=correlation_id or str(uuid4()),
                        details={"provider_status": result.status, "terminal_state_preserved": True},
                    ))
                    session.flush()
                    return self._record(job)
                job.status = "completed"
                job.last_provider_status = result.status
                job.last_error_category = None
                job.last_error_details = None
                job.safe_to_retry = False
                job.completed_at = observed_at
                invoice.processing_status = state
                submission.provider_invoice_id = result.provider_invoice_id or submission.provider_invoice_id
                submission.status = terminal_submission_status
                submission.error_code = "validation_failed" if result.status == "validation_failed" else None
                submission.message = result.message
                submission.retry_after_seconds = result.retry_after_seconds
                self._clear_lease(job)
                session.add(self._audit(
                    invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                    event_type=event_type, from_state=prior_state, to_state=state,
                    actor_type="worker", actor_id=lease.worker_id,
                    correlation_id=correlation_id or str(uuid4()),
                    details={"provider_status": result.status, "job_status": "completed", "attempt_count": job.attempt_count},
                ))
                session.flush()
                return self._record(job)
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def schedule(
        self,
        lease: JobLease,
        *,
        job_type: JobType,
        delay_seconds: float,
        error_category: str,
        error_details: str,
        safe_to_retry: bool,
        provider_status: str | None = None,
        retry_after_seconds: int | None = None,
        invoice_status_override: InvoiceProcessingStatus | None = None,
        now: datetime | None = None,
        correlation_id: str | None = None,
    ) -> JobRecord:
        observed_at = now or datetime.now(timezone.utc)
        try:
            with self._session_factory.begin() as session:
                job, invoice, submission = self._lease_is_current(session, lease, observed_at)
                prior_state = invoice.processing_status
                if prior_state in {"accepted", "rejected"}:
                    job.status = "completed"
                    job.completed_at = observed_at
                    job.last_error_category = "retry_ignored_after_terminal_state"
                    job.last_error_details = "A confirmed terminal invoice state takes precedence over this stale worker outcome."
                    self._clear_lease(job)
                    session.add(self._audit(
                        invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                        event_type="job.terminal_retry_ignored", from_state=prior_state, to_state=prior_state,
                        actor_type="worker", actor_id=lease.worker_id,
                        correlation_id=correlation_id or str(uuid4()),
                        details={"error_category": error_category, "terminal_state_preserved": True},
                    ))
                    session.flush()
                    return self._record(job)
                job.job_type = job_type
                job.last_error_category = error_category[:48]
                job.last_error_details = error_details[:300]
                job.last_provider_status = provider_status
                job.safe_to_retry = safe_to_retry
                submission.retry_after_seconds = retry_after_seconds
                submission.error_code = error_category[:40]
                submission.message = error_details[:300]
                if job.attempt_count >= job.max_attempts:
                    if safe_to_retry and job_type == "submit_invoice":
                        job.status = "dead_lettered"
                        invoice.processing_status = "failed"
                        submission.status = "queued"
                        job.last_error_category = f"exhausted_{error_category}"[:48]
                        event_type = "job.dead_lettered"
                    else:
                        job.status = "manual_review"
                        invoice.processing_status = "manual_review"
                        submission.status = "uncertain"
                        job.last_error_category = f"manual_review_{error_category}"[:48]
                        event_type = "job.manual_review"
                    job.completed_at = observed_at
                    job.scheduled_at = observed_at
                else:
                    job.status = "retry_scheduled"
                    job.scheduled_at = observed_at + timedelta(seconds=max(0.0, delay_seconds))
                    job.completed_at = None
                    if invoice_status_override is not None:
                        invoice.processing_status = invoice_status_override
                    elif job_type == "reconcile_submission":
                        invoice.processing_status = "submission_uncertain"
                        submission.status = "uncertain"
                    else:
                        invoice.processing_status = "retry_scheduled"
                        submission.status = "queued"
                    if invoice_status_override == "provider_pending":
                        submission.status = "pending"
                    event_type = "job.retry_scheduled"
                self._clear_lease(job)
                session.add(self._audit(
                    invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                    event_type=event_type, from_state=prior_state, to_state=invoice.processing_status,
                    actor_type="worker", actor_id=lease.worker_id,
                    correlation_id=correlation_id or str(uuid4()),
                    details={
                        "job_status": job.status, "next_job_type": job.job_type,
                        "attempt_count": job.attempt_count, "scheduled_at": job.scheduled_at.isoformat(),
                        "safe_to_retry": safe_to_retry, "retry_after_seconds": retry_after_seconds,
                    },
                ))
                session.flush()
                return self._record(job)
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def request_recovery(self, invoice_id: str, action: str, correlation_id: str, tenant_id: UUID = DEFAULT_TENANT_ID) -> JobRecord | None:
        try:
            parsed = UUID(invoice_id)
        except ValueError:
            return None
        if action not in {"retry", "reconcile"}:
            raise ConflictError("Recovery action must be retry or reconcile.")
        try:
            with self._session_factory.begin() as session:
                job = session.scalar(select(ProcessingJobModel).where(
                    ProcessingJobModel.invoice_id == parsed,
                    ProcessingJobModel.tenant_id == tenant_id,
                ).with_for_update())
                if job is None:
                    return None
                invoice = session.get(InvoiceModel, job.invoice_id)
                submission = session.get(ProviderSubmissionModel, job.provider_submission_id)
                if invoice is None or submission is None:
                    raise RuntimeError("Recovery job is missing related records.")
                if job.status == "manual_review" and action == "reconcile":
                    job.job_type = "reconcile_submission"
                elif job.status == "dead_lettered" and action == "retry" and job.safe_to_retry:
                    job.job_type = "submit_invoice"
                else:
                    raise ConflictError("This job state does not permit the requested recovery action.")
                prior_state = invoice.processing_status
                job.max_attempts += 1
                job.recovery_count += 1
                job.status = "pending"
                job.scheduled_at = datetime.now(timezone.utc)
                job.completed_at = None
                job.last_error_category = "operator_recovery_requested"
                job.last_error_details = "Local development operator requested a state-checked recovery."
                invoice.processing_status = "submission_uncertain" if action == "reconcile" else "queued"
                submission.status = "uncertain" if action == "reconcile" else "queued"
                session.add(self._audit(
                    invoice_id=invoice.id, tenant_id=job.tenant_id, job_id=job.id,
                    event_type="job.operator_recovery_requested", from_state=prior_state,
                    to_state=invoice.processing_status, actor_type="operator", actor_id="local-demo",
                    correlation_id=correlation_id,
                    details={"action": action, "recovery_count": job.recovery_count},
                ))
                session.flush()
                return self._record(job)
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def heartbeat(self, worker_id: str, status: str, active_job_id: str | None = None) -> None:
        now = datetime.now(timezone.utc)
        try:
            with self._session_factory.begin() as session:
                session.execute(pg_insert(WorkerHeartbeatModel).values(
                    worker_id=worker_id, status=status,
                    active_job_id=UUID(active_job_id) if active_job_id else None,
                    started_at=now, last_seen_at=now,
                ).on_conflict_do_update(
                    index_elements=[WorkerHeartbeatModel.worker_id],
                    set_={
                        "status": status,
                        "active_job_id": UUID(active_job_id) if active_job_id else None,
                        "last_seen_at": now,
                    },
                ))
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def list_workers(self) -> list[WorkerRecord]:
        try:
            with self._session_factory() as session:
                rows = session.scalars(select(WorkerHeartbeatModel).order_by(WorkerHeartbeatModel.worker_id)).all()
                return [self._worker(row) for row in rows]
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def queue_metrics(self, *, now: datetime | None = None, tenant_id: UUID = DEFAULT_TENANT_ID) -> dict[str, int | float | None]:
        observed_at = now or datetime.now(timezone.utc)
        try:
            with self._session_factory() as session:
                counts = dict(session.execute(
                    select(ProcessingJobModel.status, func.count())
                    .where(ProcessingJobModel.tenant_id == tenant_id)
                    .group_by(ProcessingJobModel.status)
                ).all())
                oldest = session.scalar(select(func.min(ProcessingJobModel.scheduled_at)).where(
                    ProcessingJobModel.tenant_id == tenant_id,
                    ProcessingJobModel.status.in_(["pending", "retry_scheduled"]),
                    ProcessingJobModel.scheduled_at <= observed_at,
                ))
                p50, p95 = session.execute(select(
                    func.percentile_cont(0.5).within_group(
                        func.extract("epoch", ProcessingJobModel.completed_at - ProcessingJobModel.created_at)
                    ),
                    func.percentile_cont(0.95).within_group(
                        func.extract("epoch", ProcessingJobModel.completed_at - ProcessingJobModel.created_at)
                    ),
                ).where(
                    ProcessingJobModel.tenant_id == tenant_id,
                    ProcessingJobModel.status == "completed",
                    ProcessingJobModel.completed_at >= observed_at - timedelta(days=1),
                )).one()
                return {
                    "pending": int(counts.get("pending", 0)),
                    "processing": int(counts.get("processing", 0)),
                    "retry_scheduled": int(counts.get("retry_scheduled", 0)),
                    "completed": int(counts.get("completed", 0)),
                    "dead_lettered": int(counts.get("dead_lettered", 0)),
                    "manual_review": int(counts.get("manual_review", 0)),
                    "attempts_total": int(session.scalar(select(func.coalesce(func.sum(ProcessingJobModel.attempt_count), 0)).where(ProcessingJobModel.tenant_id == tenant_id)) or 0),
                    "queue_depth_ready": int(counts.get("pending", 0) + counts.get("retry_scheduled", 0)),
                    "oldest_ready_job_age_seconds": max(0.0, (observed_at - oldest).total_seconds()) if oldest else None,
                    "completed_duration_p50_seconds_24h": float(p50) if p50 is not None else None,
                    "completed_duration_p95_seconds_24h": float(p95) if p95 is not None else None,
                }
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc
