"""Durable PostgreSQL webhook inbox, deduplication, and state application."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import DatabaseUnavailableError
from app.db.models import (
    AuditEventModel, InvoiceModel, ProviderSubmissionModel,
    WebhookEventModel, WebhookIntegrationModel,
)


class ConflictingWebhookEvent(Exception):
    """Provider reused a stable event ID for different signed content."""


class UnknownWebhookIntegration(Exception):
    """Signed event account is not mapped to a trusted tenant."""


class SqlAlchemyWebhookRepository:
    def __init__(self, engine: Engine, session_factory: sessionmaker[Session]) -> None:
        self._engine = engine
        self._session_factory = session_factory

    def receive(
        self, *, provider: str, provider_account_id: str, provider_event_id: str,
        event_type: str, event_timestamp: datetime, external_reference: str,
        provider_status: str, event_revision: int, payload_digest: str,
    ) -> bool:
        """Atomically map a trusted account and insert one deduplicated inbox event."""
        try:
            with self._session_factory.begin() as session:
                tenant_id = session.scalar(select(WebhookIntegrationModel.tenant_id).where(
                    WebhookIntegrationModel.provider == provider,
                    WebhookIntegrationModel.provider_account_id == provider_account_id,
                ))
                if tenant_id is None:
                    raise UnknownWebhookIntegration("Provider account is not configured.")
                inserted = session.execute(pg_insert(WebhookEventModel).values(
                    id=uuid4(), tenant_id=tenant_id, provider=provider,
                    provider_account_id=provider_account_id, provider_event_id=provider_event_id,
                    event_type=event_type, event_timestamp=event_timestamp,
                    external_reference=external_reference, provider_status=provider_status,
                    event_revision=event_revision, payload_digest=payload_digest,
                    status="pending", attempt_count=0,
                ).on_conflict_do_nothing(constraint="uq_webhook_events_provider_event").returning(WebhookEventModel.id)).scalar_one_or_none()
                if inserted is not None:
                    return True
                existing = session.scalar(select(WebhookEventModel).where(
                    WebhookEventModel.provider == provider,
                    WebhookEventModel.provider_account_id == provider_account_id,
                    WebhookEventModel.provider_event_id == provider_event_id,
                ))
                if existing is None or existing.payload_digest != payload_digest:
                    raise ConflictingWebhookEvent("Webhook event ID was reused with different content.")
                return False
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc

    def process_one(self, *, now: datetime | None = None, max_attempts: int = 5) -> bool:
        observed = now or datetime.now(timezone.utc)
        try:
            with self._session_factory.begin() as session:
                event = session.scalar(
                    select(WebhookEventModel).where(
                        WebhookEventModel.status.in_(["pending", "retry_scheduled"]),
                        WebhookEventModel.next_attempt_at <= observed,
                    ).order_by(WebhookEventModel.next_attempt_at, WebhookEventModel.received_at)
                    .limit(1).with_for_update(skip_locked=True)
                )
                if event is None:
                    return False
                invoice = session.scalar(
                    select(InvoiceModel).join(
                        ProviderSubmissionModel, ProviderSubmissionModel.invoice_id == InvoiceModel.id
                    ).where(
                        InvoiceModel.tenant_id == event.tenant_id,
                        ProviderSubmissionModel.external_reference == event.external_reference,
                        ProviderSubmissionModel.provider == event.provider,
                    ).with_for_update(of=InvoiceModel)
                )
                event.attempt_count += 1
                if invoice is None:
                    if event.attempt_count >= max_attempts:
                        event.status = "failed"
                        event.error_category = "invoice_reference_unresolved"
                    else:
                        event.status = "retry_scheduled"
                        event.error_category = "invoice_reference_not_yet_available"
                        event.next_attempt_at = observed + timedelta(seconds=min(60, 2 ** event.attempt_count))
                    return True
                submission = session.scalar(select(ProviderSubmissionModel).where(
                    ProviderSubmissionModel.invoice_id == invoice.id,
                    ProviderSubmissionModel.provider == event.provider,
                ).with_for_update())
                if submission is None:
                    event.status = "failed"
                    event.error_category = "provider_submission_not_found"
                    return True
                correlation_id = str(uuid4())
                old_state = invoice.processing_status
                if event.event_revision <= invoice.provider_event_revision:
                    event.status = "processed"
                    event.processed_at = observed
                    event.error_category = None
                    session.add(AuditEventModel(
                        tenant_id=invoice.tenant_id, invoice_id=invoice.id, job_id=None,
                        event_type="webhook.stale_event_ignored", from_state=old_state, to_state=old_state,
                        actor_type="provider", actor_id=event.provider_account_id,
                        correlation_id=correlation_id,
                        details={"provider_event_id": event.provider_event_id, "revision": event.event_revision},
                    ))
                    return True
                target = {"pending": "provider_pending", "accepted": "accepted", "rejected": "rejected"}[event.provider_status]
                terminal = old_state in {"accepted", "rejected"}
                if terminal and target not in {old_state}:
                    event.status = "failed"
                    event.error_category = "conflicting_terminal_provider_state"
                    session.add(AuditEventModel(
                        tenant_id=invoice.tenant_id, invoice_id=invoice.id, job_id=None,
                        event_type="webhook.conflict", from_state=old_state, to_state=old_state,
                        actor_type="provider", actor_id=event.provider_account_id,
                        correlation_id=correlation_id,
                        details={"provider_event_id": event.provider_event_id, "incoming_status": event.provider_status},
                    ))
                    return True
                if terminal and target == old_state:
                    event.status = "processed"
                    event.processed_at = observed
                    invoice.provider_event_revision = event.event_revision
                    return True
                invoice.processing_status = target
                invoice.provider_event_revision = event.event_revision
                submission.status = {"pending": "pending", "accepted": "accepted", "rejected": "rejected"}[event.provider_status]
                event.status = "processed"
                event.processed_at = observed
                event.error_category = None
                session.add(AuditEventModel(
                    tenant_id=invoice.tenant_id, invoice_id=invoice.id, job_id=None,
                    event_type="webhook.status_applied", from_state=old_state, to_state=target,
                    actor_type="provider", actor_id=event.provider_account_id,
                    correlation_id=correlation_id,
                    details={"provider_event_id": event.provider_event_id, "revision": event.event_revision},
                ))
                return True
        except OperationalError as exc:
            raise DatabaseUnavailableError() from exc
