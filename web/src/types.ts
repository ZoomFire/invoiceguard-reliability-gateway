export type Party = {
  name: string;
  tax_id?: string | null;
  email?: string | null;
};
export type InvoiceLine = {
  description: string;
  quantity: string;
  unit_price: string;
  tax_amount: string;
};
export type Invoice = {
  id: string;
  reference_number: string;
  seller: Party;
  buyer: Party;
  currency: string;
  issue_date: string;
  line_items: InvoiceLine[];
  total_amount: string;
  status: string;
  processing_status: string;
  created_at: string;
};
export type InvoicePage = {
  items: Invoice[];
  page: number;
  page_size: number;
  total: number;
};
export type Job = {
  id: string;
  invoice_id: string;
  tenant_id: string;
  job_type: string;
  status: string;
  attempt_count: number;
  max_attempts: number;
  scheduled_at: string;
  lease_expires_at: string | null;
  worker_id: string | null;
  fencing_token: number;
  execution_stage: string;
  last_error_category: string | null;
  last_error_details: string | null;
  last_provider_status: string | null;
  safe_to_retry: boolean;
  recovery_count: number;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
};
export type JobPage = {
  items: Job[];
  page: number;
  page_size: number;
  total: number;
};
export type AuditEvent = {
  id: string;
  invoice_id: string;
  job_id: string | null;
  event_type: string;
  from_state: string | null;
  to_state: string | null;
  actor_type: string;
  actor_id: string | null;
  correlation_id: string;
  occurred_at: string;
  details: Record<string, unknown>;
};
export type AuditPage = {
  items: AuditEvent[];
  page: number;
  page_size: number;
  total: number;
};
export type Metrics = {
  pending: number;
  processing: number;
  retry_scheduled: number;
  completed: number;
  dead_lettered: number;
  manual_review: number;
  attempts_total: number;
  queue_depth_ready: number;
  oldest_ready_job_age_seconds: number | null;
  completed_duration_p50_seconds_24h: number | null;
  completed_duration_p95_seconds_24h: number | null;
};
export type WorkerHealth = {
  status: string;
  worker_count: number;
  healthy_worker_count: number;
  heartbeat_stale_after_seconds: number;
  items: {
    worker_id: string;
    status: string;
    active_job_id: string | null;
    last_seen_at: string;
    heartbeat_age_seconds: number;
    healthy: boolean;
  }[];
};
