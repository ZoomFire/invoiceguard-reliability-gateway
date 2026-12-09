import type {
  AuditPage,
  Invoice,
  InvoicePage,
  Job,
  JobPage,
  Metrics,
  WorkerHealth,
} from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public payload?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function request<T>(
  path: string,
  key: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("X-API-Key", key);
  if (init.body && !headers.has("Content-Type"))
    headers.set("Content-Type", "application/json");
  const response = await fetch(`/api/v1${path}`, {
    ...init,
    headers,
    signal: init.signal,
  });
  const text = await response.text();
  const data: unknown = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const body = data as {
      error?: { message?: string };
      detail?: string;
    } | null;
    throw new ApiError(
      response.status,
      body?.error?.message ??
        body?.detail ??
        `Request failed (${response.status})`,
      data,
    );
  }
  return data as T;
}

export const api = {
  invoices: (key: string, page = 1) =>
    request<InvoicePage>(`/invoices?page=${page}&page_size=20`, key),
  invoice: (key: string, id: string) =>
    request<Invoice>(`/invoices/${encodeURIComponent(id)}`, key),
  create: (
    key: string,
    body: unknown,
    idem: string,
    scenario?: string,
    signal?: AbortSignal,
  ) =>
    request<Invoice>("/invoices", key, {
      method: "POST",
      headers: {
        "Idempotency-Key": idem,
        ...(scenario ? { "X-Mock-Scenario": scenario } : {}),
      },
      body: JSON.stringify(body),
      signal,
    }),
  jobs: (key: string, page = 1, status?: string) =>
    request<JobPage>(
      `/jobs?page=${page}&page_size=20${status ? `&status=${status}` : ""}`,
      key,
    ),
  failedJobs: (key: string) =>
    request<JobPage>("/jobs/failed?page=1&page_size=50", key),
  job: (key: string, id: string) =>
    request<Job>(`/jobs/${encodeURIComponent(id)}`, key),
  events: (key: string, id: string) =>
    request<AuditPage>(
      `/invoices/${encodeURIComponent(id)}/events?page_size=100`,
      key,
    ),
  metrics: (key: string) => request<Metrics>("/metrics", key),
  workerHealth: (key: string) => request<WorkerHealth>("/workers/health", key),
  recover: (key: string, invoiceId: string, action: "retry" | "reconcile") =>
    request<Job>(`/invoices/${encodeURIComponent(invoiceId)}/retry`, key, {
      method: "POST",
      body: JSON.stringify({ action }),
    }),
  webhookProbe: (signal?: AbortSignal) =>
    fetch("/api/v1/webhooks/mock-provider", {
      method: "POST",
      headers: {
        "X-Webhook-Timestamp": String(Math.floor(Date.now() / 1000)),
        "X-Webhook-Event-Id": crypto.randomUUID(),
        "X-Webhook-Signature": "v1=invalid-demo-signature",
        "Content-Type": "application/json",
      },
      body: "{}",
      signal,
    }),
};

export function syntheticInvoice() {
  const cents = (Math.random() * 90000 + 1000) | 0;
  const taxCents = Math.round(cents * 0.05);
  const money = (amount: number) =>
    `${Math.floor(amount / 100)}.${String(amount % 100).padStart(2, "0")}`;
  const subtotal = money(cents);
  const tax = money(taxCents);
  const total = money(cents + taxCents);
  const suffix = crypto.randomUUID().slice(0, 8).toUpperCase();
  return {
    reference_number: `DEMO-${suffix}`,
    seller: { name: "Northstar Studio", tax_id: "DEMO-SELLER" },
    buyer: { name: "Cedar & Co.", email: "finance@example.test" },
    currency: "USD",
    issue_date: new Date().toISOString().slice(0, 10),
    line_items: [
      {
        description: "InvoiceGuard synthetic demo service",
        quantity: "1.000",
        unit_price: subtotal,
        tax_amount: tax,
      },
    ],
    total_amount: total,
  };
}
