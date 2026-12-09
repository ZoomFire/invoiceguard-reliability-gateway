"""Version 1 invoice and system routes."""

import logging
import hashlib
from datetime import datetime
from datetime import timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict
from app.core.auth import Principal, require_scope
from app.core.webhook_signatures import verify_mock_webhook
from app.core.rate_limit import consume
from app.repositories.webhooks import ConflictingWebhookEvent, SqlAlchemyWebhookRepository, UnknownWebhookIntegration
from pydantic import Field

from app.core.errors import ConflictError, DatabaseUnavailableError, NotFoundError
from app.repositories.jobs import SqlAlchemyJobRepository
from app.repositories.invoices import InvoiceRepository
from app.schemas.invoice import InvoiceCreate, InvoiceList, InvoiceRead
from app.services.invoices import InvoiceService


class ProviderSubmissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    invoice_id: str
    provider: str
    external_reference: str
    provider_invoice_id: str | None
    status: str
    error_code: str | None
    retry_after_seconds: int | None
    message: str | None
    correlation_id: str
    job_id: str | None = None
    created_at: datetime
    updated_at: datetime


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    invoice_id: str
    tenant_id: str
    job_type: str
    status: str
    attempt_count: int
    max_attempts: int
    scheduled_at: datetime
    lease_expires_at: datetime | None
    worker_id: str | None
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


class JobListRead(BaseModel):
    items: list[JobRead]
    page: int
    page_size: int
    total: int


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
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


class AuditEventListRead(BaseModel):
    items: list[AuditEventRead]
    page: int
    page_size: int
    total: int


class RecoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["retry", "reconcile"]


class MockWebhookPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    provider_account_id: str = Field(min_length=1, max_length=120)
    event_type: Literal["invoice.status.changed"]
    occurred_at: datetime
    external_reference: str = Field(min_length=1, max_length=200)
    status: Literal["pending", "accepted", "rejected"]
    revision: int = Field(ge=1, le=2_147_483_647)


MockScenario = Literal[
    "success", "validation", "before_accept_timeout", "after_accept_timeout",
    "rate_limit", "unavailable", "malformed", "duplicate",
]


def get_job_repository(request: Request) -> SqlAlchemyJobRepository:
    repository: SqlAlchemyJobRepository | None = request.app.state.job_repository
    if repository is None:
        raise DatabaseUnavailableError("Job queue is unavailable.")
    return repository


router = APIRouter(prefix="/api/v1")
logger = logging.getLogger("invoiceguard.api")


@router.post("/webhooks/mock-provider", tags=["webhooks"], status_code=status.HTTP_202_ACCEPTED)
async def receive_mock_webhook(
    request: Request,
    response: Response,
    webhook_timestamp: Annotated[str, Header(alias="X-Webhook-Timestamp")],
    webhook_event_id: Annotated[str, Header(alias="X-Webhook-Event-Id", min_length=1, max_length=120)],
    webhook_signature: Annotated[str, Header(alias="X-Webhook-Signature")],
) -> dict[str, object]:
    """Authenticate exact request bytes and durably enqueue one mock-provider event."""
    settings = request.app.state.settings
    if not settings.mock_webhook_secret:
        raise HTTPException(503, "Webhook integration is not configured.")
    try:
        timestamp = int(webhook_timestamp)
        occurred_at = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    except (ValueError, OverflowError, OSError):
        raise HTTPException(401, "Webhook authentication failed.") from None
    now = datetime.now(timezone.utc)
    if abs((now - occurred_at).total_seconds()) > settings.webhook_max_clock_skew_seconds:
        raise HTTPException(401, "Webhook authentication failed.")
    raw_body = await request.body()
    if len(raw_body) > settings.webhook_max_payload_bytes:
        raise HTTPException(413, "Webhook payload is too large.")
    if not verify_mock_webhook(settings.mock_webhook_secret, webhook_timestamp, webhook_event_id, raw_body, webhook_signature):
        logger.warning("webhook authentication rejected", extra={"event_id": webhook_event_id[:80], "request_id": getattr(request.state, "request_id", None)})
        raise HTTPException(401, "Webhook authentication failed.")
    try:
        payload = MockWebhookPayload.model_validate_json(raw_body)
    except Exception as exc:
        raise HTTPException(422, "Webhook payload is invalid.") from exc
    occurred = payload.occurred_at
    if occurred.tzinfo is None:
        raise HTTPException(422, "Webhook event timestamp must include a timezone.")
    wait = consume(f"webhook-account:{payload.provider_account_id}", per_minute=settings.webhook_rate_limit_per_minute)
    if wait is not None:
        raise HTTPException(429, "Webhook delivery quota exceeded.", headers={"Retry-After": str(wait)})
    repository: SqlAlchemyWebhookRepository | None = request.app.state.webhook_repository
    if repository is None:
        raise HTTPException(503, "Webhook storage is unavailable.")
    try:
        inserted = repository.receive(
            provider="mock_marmin", provider_account_id=payload.provider_account_id,
            provider_event_id=webhook_event_id, event_type=payload.event_type,
            event_timestamp=occurred, external_reference=payload.external_reference,
            provider_status=payload.status, event_revision=payload.revision,
            payload_digest=hashlib.sha256(raw_body).hexdigest(),
        )
    except UnknownWebhookIntegration as exc:
        raise HTTPException(401, "Webhook authentication failed.") from exc
    except ConflictingWebhookEvent as exc:
        logger.warning("webhook event identifier conflict", extra={"event_id": webhook_event_id[:80], "request_id": getattr(request.state, "request_id", None)})
        raise HTTPException(409, "Webhook event identifier conflicts with prior content.") from exc
    response.status_code = status.HTTP_202_ACCEPTED if inserted else status.HTTP_200_OK
    logger.info("webhook durably accepted", extra={
        "event_id": webhook_event_id, "provider_account_id": payload.provider_account_id,
        "duplicate": not inserted, "request_id": getattr(request.state, "request_id", None),
    })
    return {"accepted": True, "duplicate": not inserted}




def get_invoice_service(request: Request) -> InvoiceService:
    """Provide the app-scoped repository to a route service."""
    repository: InvoiceRepository = request.app.state.invoice_repository
    if repository is None:
        raise DatabaseUnavailableError()
    return InvoiceService(repository)


@router.get("", tags=["system"])
def api_info() -> dict[str, str]:
    return {"name": "InvoiceGuard API", "version": "v1"}


@router.post(
    "/invoices",
    response_model=InvoiceRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {
            "description": "Invoice created or the original successful response replayed.",
            "headers": {
                "Idempotency-Replayed": {
                    "description": "true when this response replays a prior committed result; false for the first create.",
                    "schema": {"type": "string", "enum": ["true", "false"]},
                }
            },
        },
        409: {"description": "Idempotency key reused with different data or invoice reference already exists."},
    },
    tags=["invoices"],
)
def create_invoice(
    payload: InvoiceCreate,
    response: Response,
    request: Request,
    idempotency_key: Annotated[
        str,
        Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=128,
            pattern=r"^[A-Za-z0-9._:-]+$",
            description="Required opaque key (1–128 ASCII letters, digits, dot, underscore, colon, or hyphen).",
        ),
    ],
    mock_scenario: MockScenario | None = Header(default=None, alias="X-Mock-Scenario"),
    service: InvoiceService = Depends(get_invoice_service),
    principal: Principal = Depends(require_scope("invoices:write")),
) -> InvoiceRead:
    settings = request.app.state.settings
    if mock_scenario is not None and (settings.provider_mode != "mock" or settings.app_env not in {"development", "test"}):
        raise ConflictError("Mock failure scenarios are available only in local development/test mock mode.")
    invoice, replayed = service.create_idempotent(
        payload,
        idempotency_key,
        correlation_id=request.state.request_id,
        mock_scenario=mock_scenario,
        max_attempts=settings.worker_max_attempts,
        tenant_id=principal.tenant_id,
    )
    response.headers["Idempotency-Replayed"] = "true" if replayed else "false"
    logger.info(
        "invoice creation completed",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "operation": "invoice.create.v1",
            "idempotency_replayed": replayed,
            "processing_status": invoice.processing_status,
        },
    )
    return invoice


@router.get("/invoices", response_model=InvoiceList, tags=["invoices"])
def list_invoices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: InvoiceService = Depends(get_invoice_service),
    principal: Principal = Depends(require_scope("invoices:read")),
) -> InvoiceList:
    return service.list(page=page, page_size=page_size, tenant_id=principal.tenant_id)


@router.get("/invoices/{invoice_id}", response_model=InvoiceRead, tags=["invoices"])
def get_invoice(
    invoice_id: str,
    service: InvoiceService = Depends(get_invoice_service),
    principal: Principal = Depends(require_scope("invoices:read")),
) -> InvoiceRead:
    invoice = service.get(invoice_id, principal.tenant_id)
    if invoice is None:
        raise NotFoundError("Invoice was not found.")
    return invoice


@router.post(
    "/invoices/{invoice_id}/provider-submissions",
    response_model=ProviderSubmissionRead,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["provider submissions"],
)
def submit_invoice_to_provider(
    invoice_id: str,
    response: Response,
    repository: SqlAlchemyJobRepository = Depends(get_job_repository),
    principal: Principal = Depends(require_scope("invoices:write")),
) -> ProviderSubmissionRead:
    job = repository.get_job_for_invoice(invoice_id, principal.tenant_id)
    submission = repository.get_provider_submission_for_invoice(invoice_id, principal.tenant_id)
    if job is None or submission is None:
        raise NotFoundError("Invoice was not found.")
    if job.status in {"completed", "dead_lettered", "manual_review"}:
        response.status_code = status.HTTP_200_OK
    return ProviderSubmissionRead(
        id=str(submission.id), invoice_id=str(submission.invoice_id), provider=submission.provider,
        external_reference=submission.external_reference, provider_invoice_id=submission.provider_invoice_id,
        status=submission.status, error_code=submission.error_code,
        retry_after_seconds=submission.retry_after_seconds, message=submission.message,
        correlation_id=submission.correlation_id, job_id=str(job.id),
        created_at=submission.created_at, updated_at=submission.updated_at,
    )


@router.get(
    "/provider-submissions/{submission_id}",
    response_model=ProviderSubmissionRead,
    tags=["provider submissions"],
)
def get_provider_submission(
    submission_id: str,
    repository: SqlAlchemyJobRepository = Depends(get_job_repository),
    principal: Principal = Depends(require_scope("invoices:read")),
) -> ProviderSubmissionRead:
    submission = repository.get_provider_submission(submission_id, principal.tenant_id)
    if submission is None:
        raise NotFoundError("Provider submission was not found.")
    job = repository.get_job_for_invoice(str(submission.invoice_id), principal.tenant_id)
    return ProviderSubmissionRead(
        id=str(submission.id), invoice_id=str(submission.invoice_id), provider=submission.provider,
        external_reference=submission.external_reference, provider_invoice_id=submission.provider_invoice_id,
        status=submission.status, error_code=submission.error_code,
        retry_after_seconds=submission.retry_after_seconds, message=submission.message,
        correlation_id=submission.correlation_id, job_id=str(job.id) if job else None,
        created_at=submission.created_at, updated_at=submission.updated_at,
    )


@router.get("/jobs/failed", response_model=JobListRead, tags=["jobs"])
def list_failed_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    repository: SqlAlchemyJobRepository = Depends(get_job_repository),
    principal: Principal = Depends(require_scope("jobs:read")),
) -> JobListRead:
    rows, total = repository.list_jobs((page - 1) * page_size, page_size, failed_only=True, tenant_id=principal.tenant_id)
    return JobListRead(items=[JobRead.model_validate(row) for row in rows], page=page, page_size=page_size, total=total)


@router.get("/jobs", response_model=JobListRead, tags=["jobs"])
def list_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Literal["pending", "processing", "retry_scheduled", "completed", "dead_lettered", "manual_review"] | None = Query(default=None, alias="status"),
    repository: SqlAlchemyJobRepository = Depends(get_job_repository),
    principal: Principal = Depends(require_scope("jobs:read")),
) -> JobListRead:
    rows, total = repository.list_jobs(
        (page - 1) * page_size, page_size, status_filter=status_filter, tenant_id=principal.tenant_id
    )
    return JobListRead(items=[JobRead.model_validate(row) for row in rows], page=page, page_size=page_size, total=total)


@router.get("/jobs/{job_id}", response_model=JobRead, tags=["jobs"])
def get_job(job_id: str, repository: SqlAlchemyJobRepository = Depends(get_job_repository), principal: Principal = Depends(require_scope("jobs:read"))) -> JobRead:
    job = repository.get_job(job_id, principal.tenant_id)
    if job is None:
        raise NotFoundError("Processing job was not found.")
    return JobRead.model_validate(job)


@router.get("/invoices/{invoice_id}/events", response_model=AuditEventListRead, tags=["audit events"])
def list_invoice_events(
    invoice_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    jobs: SqlAlchemyJobRepository = Depends(get_job_repository),
    invoices: InvoiceService = Depends(get_invoice_service),
    principal: Principal = Depends(require_scope("audit:read")),
) -> AuditEventListRead:
    if invoices.get(invoice_id, principal.tenant_id) is None:
        raise NotFoundError("Invoice was not found.")
    rows, total = jobs.list_invoice_events(invoice_id, (page - 1) * page_size, page_size, principal.tenant_id)
    return AuditEventListRead(
        items=[AuditEventRead.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.post("/invoices/{invoice_id}/retry", response_model=JobRead, status_code=status.HTTP_202_ACCEPTED, tags=["operations"])
def request_invoice_recovery(
    invoice_id: str,
    payload: RecoveryRequest,
    request: Request,
    repository: SqlAlchemyJobRepository = Depends(get_job_repository),
    principal: Principal = Depends(require_scope("admin:recovery")),
) -> JobRead:
    settings = request.app.state.settings
    if settings.app_env not in {"development", "test"}:
        raise ConflictError("Manual recovery controls are restricted to local development and test environments.")
    job = repository.request_recovery(invoice_id, payload.action, request.state.request_id, principal.tenant_id)
    if job is None:
        raise NotFoundError("Invoice processing job was not found.")
    return JobRead.model_validate(job)


@router.get("/metrics", tags=["operations"])
def get_queue_metrics(repository: SqlAlchemyJobRepository = Depends(get_job_repository), principal: Principal = Depends(require_scope("ops:read"))) -> dict[str, int | float | None]:
    """Current queue counts and rolling completed-job latency; no synthetic rates."""
    return repository.queue_metrics(tenant_id=principal.tenant_id)


@router.get("/workers/health", tags=["operations"])
def get_worker_health(request: Request, repository: SqlAlchemyJobRepository = Depends(get_job_repository), principal: Principal = Depends(require_scope("admin:ops"))) -> dict[str, object]:
    now = datetime.now(timezone.utc)
    threshold = request.app.state.settings.worker_heartbeat_stale_seconds
    workers = repository.list_workers()
    items = []
    for worker in workers:
        age = max(0.0, (now - worker.last_seen_at).total_seconds())
        items.append({
            "worker_id": worker.worker_id,
            "status": worker.status,
            "active_job_id": worker.active_job_id,
            "last_seen_at": worker.last_seen_at,
            "heartbeat_age_seconds": round(age, 3),
            "healthy": age <= threshold and worker.status != "stopping",
        })
    healthy = sum(1 for item in items if item["healthy"])
    return {
        "status": "healthy" if healthy else "no_healthy_workers",
        "worker_count": len(items),
        "healthy_worker_count": healthy,
        "heartbeat_stale_after_seconds": threshold,
        "items": items,
    }
