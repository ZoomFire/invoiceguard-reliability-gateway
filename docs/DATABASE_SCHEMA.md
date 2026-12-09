# InvoiceGuard database schema

## Phase 2 entity relationship diagram

```mermaid
erDiagram
    TENANTS ||--o{ INVOICES : owns
    INVOICES ||--|{ INVOICE_ITEMS : contains
    TENANTS ||--o{ IDEMPOTENCY_RECORDS : scopes
    INVOICES ||--o{ IDEMPOTENCY_RECORDS : response_reference
    TENANTS ||--o{ PROCESSING_JOBS : future_scope
    INVOICES ||--o{ PROCESSING_JOBS : future_scope
    TENANTS ||--o{ API_KEYS : future_scope
    TENANTS ||--o{ AUDIT_LOGS : future_scope
    INVOICES ||--o{ AUDIT_LOGS : future_scope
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

The MVP implements `tenants`, `invoices`, `invoice_items`, and `idempotency_records`. A deterministic development tenant is created by the migration because tenant authentication is not implemented; the public API uses this tenant without accepting tenant selection. API keys, durable processing jobs, webhook inbox, and audit logs are future tables shown for context only.

## Design and integrity decisions

- UUID primary keys are portable across processes and do not reveal sequence volume.
- `UNIQUE (tenant_id, reference_number)` protects invoice references even when concurrent requests race. It is not yet the Phase 3 idempotency-key contract.
- `UNIQUE (tenant_id, operation, idempotency_key)` gives request retries a durable tenant/operation scope; matching fingerprints point to the existing invoice, and mismatches return 409.
- Idempotency completion, invoice header and items share one transaction. The replay record stores an invoice reference and HTTP status rather than another copy of financial response JSON.
- Invoice totals use PostgreSQL `NUMERIC(14, 2)`; quantity uses `NUMERIC(12, 3)`. No floating-point database type is used.
- `CHECK` constraints reject negative monetary values and non-positive quantities. The API performs richer cross-field total validation.
- Invoice item position is unique per invoice. `invoice_items.invoice_id` references invoices with `ON DELETE RESTRICT`; there is no invoice DELETE API, preserving financial records by default.
- Tenant deletion is restricted when invoices exist. Audit data (future) must not cascade away with invoices.
- `(tenant_id, created_at DESC, id ASC)` supports the current tenant-scoped listing order and stable tie-breaker. The unique tenant/reference constraint already creates an index for reference lookup.
- `created_at`/`updated_at` are timezone-aware and stored in PostgreSQL as `timestamptz`.

## Future relationship notes

- Tenant 1-to-many invoices, API keys, jobs, and audit events.
- Invoice 1-to-many line items, jobs/attempt records, webhook events, and audit events.
- No many-to-many relationship is currently needed; if users later share permissions across tenants, a join table may become justified.
- A future webhook event may arrive before an invoice is locally matched; its external reference should remain queryable even when no invoice foreign key can yet be assigned.

## Deletion policy

Current API has no delete route. Foreign keys use `RESTRICT` rather than cascading invoice deletion to line items. Future retention and legal erasure policy needs an explicit product decision; financial audit records must not disappear as an accidental side effect.

## Applied migrations

- `20261209_01`: create tenants, invoices and invoice items; seed the development tenant.
- `20261209_02`: replace the initial tenant/created index with the composite index used by the current list query.
- `20261209_03`: add tenant/operation-scoped idempotency records with state/response-shape checks and invoice/tenant foreign keys.

All three revisions are applied to dev and test. The test database was downgraded/upgraded in Phase 2 through revisions 01 and 02; Phase 3 revision 03 was then applied additively to both databases. The dev database (which contains the live demo invoice) was never downgraded.
