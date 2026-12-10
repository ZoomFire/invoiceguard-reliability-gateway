# InvoiceGuard database schema

## Phase 2 entity relationship diagram (historical subset)

```mermaid
erDiagram
    TENANTS ||--o{ INVOICES : owns
    INVOICES ||--|{ INVOICE_ITEMS : contains
    TENANTS ||--o{ IDEMPOTENCY_RECORDS : scopes
    INVOICES ||--o{ IDEMPOTENCY_RECORDS : response_reference
    TENANTS ||--o{ PROCESSING_JOBS : scopes
    INVOICES ||--o{ PROCESSING_JOBS : processes
    TENANTS ||--o{ API_KEYS : future_scope
    TENANTS ||--o{ AUDIT_EVENTS : scopes
    INVOICES ||--o{ AUDIT_EVENTS : records
    PROCESSING_JOBS ||--o{ AUDIT_EVENTS : generates
    INVOICES ||--o{ WEBHOOK_EVENTS : future_scope

    TENANTS {
        uuid id PK
        varchar name UK
        varchar status
        timestamptz created_at
        timestamptz updated_at
    }
    INVOICES {
        uuid id PK
        uuid tenant_id FK
        varchar reference_number
        varchar seller_name
        varchar buyer_name
        char currency
        date issue_date
        numeric subtotal
        numeric tax_amount
        numeric total_amount
        varchar status
        timestamptz created_at
        timestamptz updated_at
    }
    INVOICE_ITEMS {
        uuid id PK
        uuid invoice_id FK
        integer position
        varchar description
        numeric quantity
        numeric unit_price
        numeric tax_amount
        numeric line_total
    }
    IDEMPOTENCY_RECORDS {
        uuid id PK
        uuid tenant_id FK
        varchar operation
        varchar idempotency_key
        varchar request_fingerprint
        varchar state
        uuid invoice_id FK
        integer response_status
        timestamptz created_at
        timestamptz completed_at
    }
```

The diagram above shows the Phase 2 core only. The current schema also implements `api_keys`, `webhook_integrations`, and `webhook_events`; API keys derive tenant identity and scopes, while provider-account mappings bind webhook accounts to tenants. The current full table inventory is listed in `app/db/models.py` and the [Phase 10 capability matrix](PROJECT_CAPABILITY_MATRIX.md).

## Design and integrity decisions

- UUID primary keys are portable across processes and do not reveal sequence volume.
- `UNIQUE (tenant_id, reference_number)` protects invoice references even when concurrent requests race. A separate `UNIQUE (tenant_id, operation, idempotency_key)` protects the Phase 3 request-replay contract.
- `UNIQUE (tenant_id, operation, idempotency_key)` gives request retries a durable tenant/operation scope; matching fingerprints point to the existing invoice, and mismatches return 409.
- Idempotency completion, invoice header and items share one transaction. The replay record stores an invoice reference and HTTP status rather than another copy of financial response JSON.
- Invoice totals use PostgreSQL `NUMERIC(14, 2)`; quantity uses `NUMERIC(12, 3)`. No floating-point database type is used.
- `CHECK` constraints reject negative monetary values and non-positive quantities. The API performs richer cross-field total validation.
- Invoice item position is unique per invoice. `invoice_items.invoice_id` references invoices with `ON DELETE RESTRICT`; there is no invoice DELETE API, preserving financial records by default.
- Tenant deletion is restricted when dependent business, key, job, submission, or audit records exist. Audit data must not cascade away with invoices.
- `(tenant_id, created_at DESC, id ASC)` supports the current tenant-scoped listing order and stable tie-breaker. The unique tenant/reference constraint already creates an index for reference lookup.
- `created_at`/`updated_at` are timezone-aware and stored in PostgreSQL as `timestamptz`.

## Future relationship notes

- Tenant 1-to-many invoices, API keys, jobs, and audit events.
- Invoice 1-to-many line items, jobs and audit events. Webhook inbox records associate by provider/account/external reference; the inbox may arrive before a local invoice match.
- No many-to-many relationship is currently needed; if users later share permissions across tenants, a join table may become justified.
- A webhook event may arrive before an invoice is locally matched; its external reference remains queryable even when no invoice foreign key can yet be assigned.

## Deletion policy

Current API has no delete route. Foreign keys use `RESTRICT` rather than cascading invoice deletion to line items. Future retention and legal erasure policy needs an explicit product decision; financial audit records must not disappear as an accidental side effect.

## Applied migrations

- `20261209_01`: create tenants, invoices and invoice items; seed the development tenant.
- `20261209_02`: replace the initial tenant/created index with the composite index used by the current list query.
- `20261209_03`: add tenant/operation-scoped idempotency records with state/response-shape checks and invoice/tenant foreign keys.

Revisions through `20261209_07` are applied to dev and test. Revision 07 adds API-key metadata and webhook integration/inbox records. The dev database (which contains demo invoices) was migrated additively.

## Phase 5 additions

Revision `20261209_06` is the current additive migration. It adds `invoices.processing_status`, durable `processing_jobs`, append-only `audit_events`, and `worker_heartbeats`; replaces the provider-submission status check to support queued work; and adds indexes for due jobs and expired leases. Invoice business `status` remains `received` while asynchronous `processing_status` evolves independently. Details and operational reasoning are in [queue architecture](QUEUE_ARCHITECTURE.md).

---

## Phase 6 addendum

Migration `20261209_07` adds:

- `api_keys`: tenant FK, unique public lookup prefix, SHA-256 digest, JSON scopes, active/revoked state, created/revoked timestamps and optional expiry. Plaintext never reaches this table.
- `webhook_integrations`: unique `(provider, provider_account_id)` trusted mapping to tenant.
- `webhook_events`: normalized fields only, payload SHA-256 digest, provider/account/event uniqueness, state/attempt timestamps and bounded error category. A partial index finds eligible inbox rows. Raw body/signature/secret are not persisted.
- `invoices.provider_event_revision`: applied mock revision, default zero; guards mock ordering under invoice row locks.

The main invoice queue remains `processing_jobs`, with its established lease, fencing and tenant fields. Webhook inbox state is its own durable worklist because webhook transitions are brief PostgreSQL-only operations; it does not create a redundant general purpose job payload.

Tenant foreign keys are relational integrity. Route-level tenant filters are authorization. Foreign keys alone do not prevent cross-tenant reads; row-level security is not enabled.
