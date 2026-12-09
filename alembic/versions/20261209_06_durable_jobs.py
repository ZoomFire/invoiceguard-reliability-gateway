"""Add the durable PostgreSQL worker queue and invoice processing state."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261209_06"
down_revision = "20261209_05"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "invoices",
        sa.Column("processing_status", sa.String(32), server_default="received", nullable=False),
    )
    op.create_check_constraint(
        "ck_invoices_processing_status",
        "invoices",
        "processing_status IN ('received','queued','processing','provider_pending','retry_scheduled','submission_uncertain','reconciling','accepted','rejected','failed','manual_review')",
    )
    op.drop_constraint("ck_provider_submissions_status", "provider_submissions", type_="check")
    op.create_check_constraint(
        "ck_provider_submissions_status",
        "provider_submissions",
        "status IN ('queued','submitting','pending','accepted','rejected','validation_failed','uncertain')",
    )

    op.create_table(
        "processing_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_submission_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dedupe_key", sa.String(220), nullable=False),
        sa.Column("job_type", sa.String(32), server_default="submit_invoice", nullable=False),
        sa.Column("status", sa.String(24), server_default="pending", nullable=False),
        sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default="5", nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("worker_id", sa.String(120), nullable=True),
        sa.Column("claim_token", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("fencing_token", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("execution_stage", sa.String(32), server_default="not_started", nullable=False),
        sa.Column("mock_scenario", sa.String(40), nullable=True),
        sa.Column("last_error_category", sa.String(48), nullable=True),
        sa.Column("last_error_details", sa.String(300), nullable=True),
        sa.Column("last_provider_status", sa.String(32), nullable=True),
        sa.Column("safe_to_retry", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("recovery_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending','processing','retry_scheduled','completed','dead_lettered','manual_review')", name="ck_processing_jobs_status"),
        sa.CheckConstraint("job_type IN ('submit_invoice','reconcile_submission')", name="ck_processing_jobs_type"),
        sa.CheckConstraint("attempt_count >= 0 AND max_attempts > 0", name="ck_processing_jobs_attempts"),
        sa.CheckConstraint("fencing_token >= 0", name="ck_processing_jobs_fencing_token"),
        sa.CheckConstraint(
            "(status = 'processing' AND worker_id IS NOT NULL AND claim_token IS NOT NULL AND lease_expires_at IS NOT NULL) "
            "OR (status <> 'processing' AND worker_id IS NULL AND claim_token IS NULL AND lease_expires_at IS NULL)",
            name="ck_processing_jobs_lease_shape",
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], name="fk_processing_jobs_tenant_id_tenants", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], name="fk_processing_jobs_invoice_id_invoices", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["provider_submission_id"], ["provider_submissions.id"], name="fk_processing_jobs_submission_id", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "dedupe_key", name="uq_processing_jobs_tenant_dedupe"),
    )
    op.create_index(
        "ix_processing_jobs_eligible", "processing_jobs", ["scheduled_at", "created_at", "id"],
        postgresql_where=sa.text("status IN ('pending','retry_scheduled')"),
    )
    op.create_index(
        "ix_processing_jobs_expired_lease", "processing_jobs", ["lease_expires_at"],
        postgresql_where=sa.text("status = 'processing'"),
    )
    op.create_index("ix_processing_jobs_invoice_created", "processing_jobs", ["invoice_id", "created_at"])
    op.create_index("ix_processing_jobs_status_created", "processing_jobs", ["status", "created_at"])

    op.create_table(
        "audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("from_state", sa.String(32), nullable=True),
        sa.Column("to_state", sa.String(32), nullable=True),
        sa.Column("actor_type", sa.String(24), nullable=False),
        sa.Column("actor_id", sa.String(120), nullable=True),
        sa.Column("correlation_id", sa.String(36), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], name="fk_audit_events_tenant_id_tenants", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], name="fk_audit_events_invoice_id_invoices", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["job_id"], ["processing_jobs.id"], name="fk_audit_events_job_id", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_events_invoice_time", "audit_events", ["invoice_id", "occurred_at", "id"])
    op.create_index("ix_audit_events_tenant_time", "audit_events", ["tenant_id", "occurred_at"])

    op.create_table(
        "worker_heartbeats",
        sa.Column("worker_id", sa.String(120), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("active_job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('idle','busy','stopping')", name="ck_worker_heartbeats_status"),
        sa.ForeignKeyConstraint(["active_job_id"], ["processing_jobs.id"], name="fk_worker_heartbeats_job_id", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("worker_id"),
    )
    op.create_index("ix_worker_heartbeats_seen", "worker_heartbeats", ["last_seen_at"])


def downgrade() -> None:
    op.drop_table("worker_heartbeats")
    op.drop_index("ix_audit_events_tenant_time", table_name="audit_events")
    op.drop_index("ix_audit_events_invoice_time", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index("ix_processing_jobs_status_created", table_name="processing_jobs")
    op.drop_index("ix_processing_jobs_invoice_created", table_name="processing_jobs")
    op.drop_index("ix_processing_jobs_expired_lease", table_name="processing_jobs")
    op.drop_index("ix_processing_jobs_eligible", table_name="processing_jobs")
    op.drop_table("processing_jobs")
    op.drop_constraint("ck_provider_submissions_status", "provider_submissions", type_="check")
    op.create_check_constraint(
        "ck_provider_submissions_status", "provider_submissions",
        # `queued` can exist when this revision is downgraded after Phase 5
        # traffic. Retain it in the earlier schema instead of rejecting valid rows.
        "status IN ('queued','submitting','pending','accepted','rejected','validation_failed','uncertain')",
    )
    op.drop_constraint("ck_invoices_processing_status", "invoices", type_="check")
    op.drop_column("invoices", "processing_status")
