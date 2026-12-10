# Business domain

## Vocabulary

- **Invoice:** a commercial record of goods/services, quantities, prices, tax amounts and parties.
- **ERP/accounting system:** the business system that owns orders, customers, ledgers and often the invoice record.
- **Electronic invoicing:** structured electronic invoice exchange or submission; the exact legal format and workflow depend on jurisdiction/provider.
- **Tax compliance:** rules imposed by a jurisdiction on invoice fields, tax calculation, identifiers, signatures, reporting and retention. InvoiceGuard does not implement jurisdictional compliance.
- **E-invoicing provider:** an external API/service that validates, transmits, or reports invoice data to another party or authority.
- **Integration platform:** software that adapts between a company's internal model and external APIs while managing delivery, errors, retries and observability.

## Why reliability matters

An API timeout does not prove that the provider rejected a financial operation. The client and provider can temporarily disagree about state. Duplicate prevention, durable audit data, safe retry rules and status reconciliation reduce operational uncertainty, but an adapter still depends on provider-supported idempotency and status lookup.

## Users and value

| User | Need | InvoiceGuard value demonstrated |
|---|---|---|
| ERP integration developer | Stable API contract, retries and correlation IDs | Versioned REST API, idempotency, queued processing and status endpoints |
| Finance operations | Know which records failed or need review | Status/job/audit views and local recovery endpoints |
| Platform reliability engineer | Understand queue and worker health | Durable jobs, leases, heartbeat and diagnostic metrics |

These are target personas for the portfolio exercise, not evidence of deployed customers or user research.

## Interview framing

Describe the business risk in plain language: “The dangerous failure is not simply an error; it is not knowing whether the provider committed the financial action.” Then connect the risk to idempotency, durable state, and reconciliation. Avoid saying the app certifies tax documents or guarantees exactly-once delivery.
