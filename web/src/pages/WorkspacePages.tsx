import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  BadgeCheck,
  Check,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  ClipboardList,
  Filter,
  KeyRound,
  LoaderCircle,
  LockKeyhole,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  Webhook,
  X,
} from "lucide-react";
import { api, ApiError } from "../api";
import { useSession } from "../session";
import type { Invoice, InvoiceLine, Metrics, WorkerHealth } from "../types";

function QueryError({ error }: { error: unknown }) {
  const e = error instanceof ApiError ? error : null;
  const details =
    e?.payload && typeof e.payload === "object"
      ? (e.payload as { error?: { details?: unknown } }).error?.details
      : undefined;
  return (
    <div className="inline-error">
      <CircleAlert />
      <div>
        <b>
          {e?.status === 401
            ? "Authentication failed"
            : e?.status === 403
              ? "Permission needed"
              : "Could not load this view"}
        </b>
        <p>
          {e?.message ??
            (error instanceof Error ? error.message : "Request failed")}
        </p>
        {e?.status === 422 && Boolean(details) && (
          <details className="api-error-details">
            <summary>Validation details</summary>
            <pre>{JSON.stringify(details, null, 2)}</pre>
          </details>
        )}
        {e?.status === 403 && (
          <Link to="/app/settings" className="text-link">
            Review API key scopes <ArrowRight size={14} />
          </Link>
        )}
      </div>
    </div>
  );
}
function LoadingRows() {
  return (
    <div className="skeleton-list" aria-label="Loading">
      <i />
      <i />
      <i />
      <i />
    </div>
  );
}
function StatusPill({ value }: { value: string }) {
  const state = value.toLowerCase().replaceAll("_", "-");
  return (
    <span className={`status-pill status-${state}`}>
      <i />
      {value.replaceAll("_", " ")}
    </span>
  );
}
function PageTitle({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="workspace-page-title">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}
function TableToolbar({ children }: { children: ReactNode }) {
  return <div className="table-toolbar">{children}</div>;
}
function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}
function formatMoney(inv: Invoice) {
  const [whole, fraction = "00"] = String(inv.total_amount).split(".");
  return `${inv.currency} ${new Intl.NumberFormat().format(BigInt(whole))}.${fraction.padEnd(2, "0").slice(0, 2)}`;
}
function decimalUnits(value: string, places: number): bigint | null {
  const text = value.trim();
  if (!/^\d+(?:\.\d*)?$/.test(text)) return null;
  const [whole, fraction = ""] = text.split(".");
  if (fraction.length > places) return null;
  return (
    BigInt(whole) * 10n ** BigInt(places) +
    BigInt((fraction + "0".repeat(places)).slice(0, places) || "0")
  );
}
function calculateCents(lines: InvoiceLine[]): bigint | null {
  let sum = 0n;
  for (const line of lines) {
    const q = decimalUnits(line.quantity, 3),
      price = decimalUnits(line.unit_price, 2),
      tax = decimalUnits(line.tax_amount, 2);
    if (q === null || price === null || tax === null) return null;
    sum += (q * price + 500n) / 1000n + tax;
  }
  return sum;
}
function centsText(cents: bigint) {
  return `${cents / 100n}.${(cents % 100n).toString().padStart(2, "0")}`;
}

export function SettingsPage() {
  const { apiKey, setApiKey } = useSession();
  const [draft, setDraft] = useState(apiKey);
  const [show, setShow] = useState(false);
  const [notice, setNotice] = useState("");
  const navigate = useNavigate();
  const location = useLocation();
  const check = useMutation({
    mutationFn: () => api.invoices(draft, 1),
    onSuccess: () => {
      setApiKey(draft.trim());
      setNotice(
        "API key verified. This session keeps the credential in memory only.",
      );
      if ((location.state as { from?: string } | null)?.from)
        navigate((location.state as { from: string }).from);
    },
  });
  const save = (e: FormEvent) => {
    e.preventDefault();
    setNotice("");
    check.mutate();
  };
  return (
    <>
      <PageTitle
        eyebrow="WORKSPACE SETTINGS"
        title="API key & settings"
        description="Connect a locally issued key for this browser tab. A valid invoices:read scope is needed to verify the connection."
      />
      <div className="settings-layout">
        <section className="settings-card">
          <div className="settings-card-head">
            <span className="settings-icon">
              <KeyRound />
            </span>
            <div>
              <h2>API access</h2>
              <p>
                Credential is held in application memory and cleared on reload.
              </p>
            </div>
          </div>
          <form onSubmit={save} className="key-form">
            <label htmlFor="api-key">InvoiceGuard API key</label>
            <div className="key-input-row">
              <input
                id="api-key"
                type={show ? "text" : "password"}
                autoComplete="off"
                spellCheck={false}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder="ig_••••••••••••••••_••••••••••••"
              />
              <button
                className="text-btn"
                type="button"
                onClick={() => setShow((x) => !x)}
              >
                {show ? "Hide" : "Show"}
              </button>
            </div>
            <small>
              Keys are never written to localStorage, sessionStorage, cookies or
              the URL.
            </small>
            <button
              className="button button-primary"
              disabled={!draft.trim() || check.isPending}
            >
              {check.isPending ? (
                <>
                  <LoaderCircle className="spin" /> Checking access…
                </>
              ) : (
                <>
                  Verify and connect <ArrowRight size={15} />
                </>
              )}
            </button>
            {check.isError && <QueryError error={check.error} />}
            {notice && (
              <div role="status" className="success-note">
                <Check />
                {notice}
              </div>
            )}
          </form>
        </section>
        <aside className="settings-aside">
          <h3>Scope guide</h3>
          <p>
            Issue keys through the local CLI with only the permissions needed.
          </p>
          <div className="scope-list">
            {[
              ["invoices:read", "Invoices and provider status"],
              ["invoices:write", "Create invoice intents"],
              ["jobs:read", "Queue and worker jobs"],
              ["audit:read", "Invoice audit history"],
              ["ops:read", "Queue metrics"],
              ["admin:recovery", "Development-only recovery"],
              ["admin:ops", "Worker health details"],
            ].map(([s, d]) => (
              <div key={s}>
                <code>{s}</code>
                <small>{d}</small>
              </div>
            ))}
          </div>
          <div className="settings-security">
            <LockKeyhole /> API authorization is enforced by the backend on
            every request. Browser routes do not grant permissions.
          </div>
        </aside>
      </div>
    </>
  );
}

export function OverviewPage() {
  const { apiKey } = useSession();
  const metrics = useQuery({
    queryKey: ["metrics", apiKey],
    queryFn: () => api.metrics(apiKey),
    enabled: Boolean(apiKey),
    refetchInterval: 15000,
    retry: false,
  });
  const invoices = useQuery({
    queryKey: ["invoices", apiKey, 1],
    queryFn: () => api.invoices(apiKey),
    enabled: Boolean(apiKey),
    retry: false,
  });
  if (metrics.isLoading || invoices.isLoading)
    return (
      <>
        <PageTitle
          eyebrow="WORKSPACE OVERVIEW"
          title="Good to see you."
          description="A clear view of invoice processing in your connected tenant."
        />
        <LoadingRows />
      </>
    );
  return (
    <>
      <PageTitle
        eyebrow="WORKSPACE OVERVIEW"
        title="Good to see you."
        description="A clear view of invoice processing in your connected tenant."
        action={
          <Link className="button button-primary" to="/app/invoices/new">
            <Plus size={16} /> New invoice
          </Link>
        }
      />
      {metrics.isError ? (
        <QueryError error={metrics.error} />
      ) : (
        <>
          <div className="metric-grid">
            {[
              [
                "Ready queue",
                metrics.data?.queue_depth_ready ?? 0,
                "Pending + scheduled retry",
              ],
              [
                "Processing",
                metrics.data?.processing ?? 0,
                "Jobs currently claimed",
              ],
              [
                "Needs attention",
                (metrics.data?.dead_lettered ?? 0) +
                  (metrics.data?.manual_review ?? 0),
                "Dead letter + manual review",
              ],
              [
                "Completed jobs",
                metrics.data?.completed ?? 0,
                "Persisted queue count",
              ],
            ].map(([label, value, sub], i) => (
              <article className="metric-card" key={label as string}>
                <span className="metric-card-icon">
                  {
                    [
                      <Activity />,
                      <RefreshCw />,
                      <AlertTriangle />,
                      <BadgeCheck />,
                    ][i]
                  }
                </span>
                <small>{label}</small>
                <b>{value}</b>
                <span>{sub}</span>
              </article>
            ))}
          </div>
          <div className="overview-secondary">
            <section className="panel invoice-panel">
              <div className="panel-title">
                <div>
                  <span className="eyebrow">LATEST ACTIVITY</span>
                  <h2>Recent invoices</h2>
                </div>
                <Link className="text-link" to="/app/invoices">
                  All invoices <ArrowRight size={14} />
                </Link>
              </div>
              {invoices.isError ? (
                <QueryError error={invoices.error} />
              ) : (
                <InvoiceTable items={invoices.data?.items ?? []} compact />
              )}
            </section>
            <section className="panel queue-panel">
              <div className="panel-title">
                <div>
                  <span className="eyebrow">DURABLE QUEUE</span>
                  <h2>Queue snapshot</h2>
                </div>
                <span className="live-data-tag">
                  <i /> API data
                </span>
              </div>
              <QueueLine
                label="Ready"
                count={metrics.data?.queue_depth_ready ?? 0}
                tone="green"
              />
              <QueueLine
                label="In process"
                count={metrics.data?.processing ?? 0}
                tone="blue"
              />
              <QueueLine
                label="Dead letter"
                count={metrics.data?.dead_lettered ?? 0}
                tone="red"
              />
              <QueueLine
                label="Manual review"
                count={metrics.data?.manual_review ?? 0}
                tone="amber"
              />
              <Link to="/app/jobs" className="queue-link">
                Open processing jobs <ArrowRight size={14} />
              </Link>
              <p className="metric-provenance">
                Live API data · refreshed every 15 seconds
              </p>
            </section>
          </div>
        </>
      )}
    </>
  );
}
function QueueLine({
  label,
  count,
  tone,
}: {
  label: string;
  count: number;
  tone: string;
}) {
  return (
    <div className="queue-line">
      <span>
        <i className={`queue-dot ${tone}`} />
        {label}
      </span>
      <b>{count}</b>
    </div>
  );
}

function InvoiceTable({
  items,
  compact = false,
}: {
  items: Invoice[];
  compact?: boolean;
}) {
  if (!items.length)
    return (
      <div className="empty-table">
        <span>
          <ClipboardList />
        </span>
        <b>No invoices to show</b>
        <p>Create one synthetic or application invoice to get started.</p>
        <Link to="/app/invoices/new" className="text-link">
          Create invoice <ArrowRight size={14} />
        </Link>
      </div>
    );
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>REFERENCE</th>
            <th>BUYER</th>
            <th>STATUS</th>
            <th>AMOUNT</th>
            <th>{compact ? "CREATED" : "ISSUED"}</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {items.map((i) => (
            <tr key={i.id}>
              <td>
                <Link className="row-primary" to={`/app/invoices/${i.id}`}>
                  {i.reference_number}
                </Link>
                <small className="row-sub">{i.id.slice(0, 8)}…</small>
              </td>
              <td>{i.buyer.name}</td>
              <td>
                <StatusPill value={i.processing_status} />
              </td>
              <td className="money-cell">{formatMoney(i)}</td>
              <td className="muted-cell">
                {formatDate(compact ? i.created_at : i.issue_date)}
              </td>
              <td>
                <Link
                  to={`/app/invoices/${i.id}`}
                  className="icon-btn row-action"
                  aria-label={`Open invoice ${i.reference_number}`}
                >
                  <ArrowUpRight size={15} />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function InvoiceListPage() {
  const { apiKey } = useSession();
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["invoices", apiKey, page],
    queryFn: () => api.invoices(apiKey, page),
    enabled: Boolean(apiKey),
    retry: false,
  });
  return (
    <>
      <PageTitle
        eyebrow="INVOICE EXPLORER"
        title="Invoices"
        description="Search, review and follow persisted invoice state."
        action={
          <Link className="button button-primary" to="/app/invoices/new">
            <Plus size={16} /> New invoice
          </Link>
        }
      />
      <section className="panel data-panel">
        <TableToolbar>
          <div className="table-search">
            <Search />
            <input
              placeholder="Search this page by reference or buyer"
              aria-label="Search invoices"
              onChange={(e) =>
                document
                  .querySelectorAll<HTMLTableRowElement>(".data-table tbody tr")
                  .forEach(
                    (row) =>
                      (row.hidden = !row.innerText
                        .toLowerCase()
                        .includes(e.target.value.toLowerCase())),
                  )
              }
            />
          </div>
          <span className="result-count">
            {q.data?.total ?? 0} invoices · live API
          </span>
          <button className="toolbar-btn" onClick={() => q.refetch()}>
            <RefreshCw size={14} /> Refresh
          </button>
        </TableToolbar>
        {q.isLoading ? (
          <LoadingRows />
        ) : q.isError ? (
          <QueryError error={q.error} />
        ) : (
          <>
            <InvoiceTable items={q.data?.items ?? []} />
            <div className="pagination">
              <span>
                Page {q.data?.page ?? page} of{" "}
                {Math.max(1, Math.ceil((q.data?.total ?? 0) / 20))} ·{" "}
                {q.data?.total ?? 0} records
              </span>
              <div>
                <button
                  disabled={page <= 1}
                  onClick={() => setPage((x) => x - 1)}
                >
                  <ChevronLeft size={15} /> Previous
                </button>
                <button
                  disabled={page * 20 >= (q.data?.total ?? 0)}
                  onClick={() => setPage((x) => x + 1)}
                >
                  Next <ChevronRight size={15} />
                </button>
              </div>
            </div>
          </>
        )}
      </section>
    </>
  );
}

const emptyLine = (): InvoiceLine => ({
  description: "",
  quantity: "1.000",
  unit_price: "0.00",
  tax_amount: "0.00",
});
export function InvoiceCreatePage() {
  const { apiKey } = useSession();
  const navigate = useNavigate();
  const [idem, setIdem] = useState<string>(() => crypto.randomUUID());
  const [reference, setReference] = useState(
    `INV-${new Date().toISOString().slice(0, 10).replaceAll("-", "")}-${crypto.randomUUID().slice(0, 4).toUpperCase()}`,
  );
  const [seller, setSeller] = useState("Northstar Studio");
  const [sellerTaxId, setSellerTaxId] = useState("");
  const [sellerEmail, setSellerEmail] = useState("");
  const [buyer, setBuyer] = useState("");
  const [buyerTaxId, setBuyerTaxId] = useState("");
  const [buyerEmail, setBuyerEmail] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [issueDate, setIssueDate] = useState(
    new Date().toISOString().slice(0, 10),
  );
  const [lines, setLines] = useState<InvoiceLine[]>([emptyLine()]);
  const [notice, setNotice] = useState("");
  const totalCents = calculateCents(lines);
  const totalText = totalCents === null ? "" : centsText(totalCents);
  const mutation = useMutation({
    mutationFn: () =>
      api.create(
        apiKey,
        {
          reference_number: reference,
          seller: {
            name: seller,
            tax_id: sellerTaxId || null,
            email: sellerEmail || null,
          },
          buyer: {
            name: buyer,
            tax_id: buyerTaxId || null,
            email: buyerEmail || null,
          },
          currency,
          issue_date: issueDate,
          line_items: lines,
          total_amount: totalText,
        },
        idem,
      ),
    onSuccess: (i) => {
      setNotice("Invoice submitted and durable job queued.");
      navigate(`/app/invoices/${i.id}`, { state: { created: true } });
    },
  });
  const field = (label: string, el: ReactNode, hint?: string) => (
    <label className="form-field">
      {label}
      {el}
      {hint && <small>{hint}</small>}
    </label>
  );
  return (
    <>
      <PageTitle
        eyebrow="INVOICE SUBMISSION"
        title="New invoice"
        description="Create one invoice intent. The server validates financial totals and commits the durable processing job. This form is not saved as a draft."
      />
      <form
        className="invoice-form"
        onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate();
        }}
      >
        <section className="form-section">
          <div className="form-section-title">
            <span>01</span>
            <div>
              <h2>Invoice details</h2>
              <p>Use your own stable reference for this business document.</p>
            </div>
          </div>
          <div className="form-grid">
            {field(
              "Invoice reference",
              <input
                required
                maxLength={80}
                value={reference}
                onChange={(e) => setReference(e.target.value)}
              />,
            )}
            {field(
              "Issue date",
              <input
                type="date"
                required
                value={issueDate}
                onChange={(e) => setIssueDate(e.target.value)}
              />,
            )}
            {field(
              "Currency",
              <select
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
              >
                <option>USD</option>
                <option>EUR</option>
                <option>INR</option>
                <option>GBP</option>
              </select>,
            )}
            <div className="form-field">
              <label htmlFor="invoice-idem">Idempotency key</label>
              <input
                id="invoice-idem"
                value={idem}
                onChange={(e) => setIdem(e.target.value)}
                required
                minLength={1}
                maxLength={128}
                pattern="[A-Za-z0-9._:-]+"
              />
              <small>
                Reuse this key only for the exact same submission intent.
              </small>
            </div>
          </div>
        </section>
        <section className="form-section">
          <div className="form-section-title">
            <span>02</span>
            <div>
              <h2>Parties</h2>
              <p>
                The API accepts a seller and buyer name, with optional contact
                fields.
              </p>
            </div>
          </div>
          <div className="form-grid">
            {field(
              "Seller name",
              <input
                required
                maxLength={120}
                value={seller}
                onChange={(e) => setSeller(e.target.value)}
              />,
            )}
            {field(
              "Buyer name",
              <input
                required
                maxLength={120}
                value={buyer}
                onChange={(e) => setBuyer(e.target.value)}
              />,
            )}
            {field(
              "Buyer tax ID (optional)",
              <input
                maxLength={40}
                value={buyerTaxId}
                onChange={(e) => setBuyerTaxId(e.target.value)}
              />,
            )}
            {field(
              "Buyer email (optional)",
              <input
                type="email"
                maxLength={254}
                placeholder="billing@example.com"
                value={buyerEmail}
                onChange={(e) => setBuyerEmail(e.target.value)}
              />,
            )}
            {field(
              "Seller tax ID (optional)",
              <input
                maxLength={40}
                value={sellerTaxId}
                onChange={(e) => setSellerTaxId(e.target.value)}
              />,
            )}
            {field(
              "Seller email (optional)",
              <input
                type="email"
                maxLength={254}
                value={sellerEmail}
                onChange={(e) => setSellerEmail(e.target.value)}
              />,
            )}
          </div>
        </section>
        <section className="form-section">
          <div className="form-section-title">
            <span>03</span>
            <div>
              <h2>Line items</h2>
              <p>
                Amounts must be nonnegative decimal strings. Tax rules are
                provided per line.
              </p>
            </div>
            <button
              type="button"
              className="toolbar-btn"
              onClick={() => setLines((x) => [...x, emptyLine()])}
            >
              <Plus size={14} /> Add line
            </button>
          </div>
          <div className="line-items-header">
            <span>DESCRIPTION</span>
            <span>QUANTITY</span>
            <span>UNIT PRICE</span>
            <span>TAX</span>
            <span />
          </div>
          {lines.map((line, index) => (
            <div className="line-item-row" key={index}>
              <input
                aria-label="Line description"
                placeholder="Service or product"
                required
                maxLength={250}
                value={line.description}
                onChange={(e) =>
                  setLines((v) =>
                    v.map((x, n) =>
                      n === index ? { ...x, description: e.target.value } : x,
                    ),
                  )
                }
              />
              <input
                aria-label="Quantity"
                type="number"
                min="0.001"
                step="0.001"
                placeholder="Qty"
                required
                value={line.quantity}
                onChange={(e) =>
                  setLines((v) =>
                    v.map((x, n) =>
                      n === index ? { ...x, quantity: e.target.value } : x,
                    ),
                  )
                }
              />
              <input
                aria-label="Unit price"
                inputMode="decimal"
                placeholder="Unit price"
                required
                value={line.unit_price}
                onChange={(e) =>
                  setLines((v) =>
                    v.map((x, n) =>
                      n === index ? { ...x, unit_price: e.target.value } : x,
                    ),
                  )
                }
              />
              <input
                aria-label="Tax amount"
                inputMode="decimal"
                placeholder="Tax"
                required
                value={line.tax_amount}
                onChange={(e) =>
                  setLines((v) =>
                    v.map((x, n) =>
                      n === index ? { ...x, tax_amount: e.target.value } : x,
                    ),
                  )
                }
              />
              <button
                type="button"
                className="icon-btn remove-line"
                aria-label="Remove line"
                disabled={lines.length === 1}
                onClick={() => setLines((v) => v.filter((_, n) => n !== index))}
              >
                <Trash2 size={15} />
              </button>
            </div>
          ))}
          <div className="invoice-summary">
            <span>
              Estimated total{" "}
              <small>Server validates this demo calculation</small>
            </span>
            <b>
              {currency} {totalText || "Check amounts"}
            </b>
          </div>
        </section>
        {mutation.isError && <QueryError error={mutation.error} />}
        {notice && (
          <div role="status" className="success-note">
            <Check />
            {notice}
          </div>
        )}
        <div className="form-actions">
          <Link to="/app/invoices" className="button button-secondary">
            Cancel
          </Link>
          <button
            className="button button-primary"
            disabled={mutation.isPending || !apiKey || totalCents === null}
          >
            {mutation.isPending ? (
              <>
                <LoaderCircle className="spin" /> Submitting…
              </>
            ) : (
              <>
                Submit invoice <ArrowRight size={15} />
              </>
            )}
          </button>
        </div>
      </form>
    </>
  );
}

export function InvoiceDetailPage() {
  const { id = "" } = useParams();
  const { apiKey } = useSession();
  const location = useLocation();
  const inv = useQuery({
    queryKey: ["invoice", apiKey, id],
    queryFn: () => api.invoice(apiKey, id),
    enabled: Boolean(apiKey && id),
    refetchInterval: (q) =>
      q.state.data?.processing_status === "accepted" ? false : 3000,
    retry: false,
  });
  const events = useQuery({
    queryKey: ["events", apiKey, id],
    queryFn: () => api.events(apiKey, id),
    enabled: Boolean(apiKey && id),
    retry: false,
  });
  const jobs = useQuery({
    queryKey: ["jobs-by-invoice", apiKey, id],
    queryFn: () => api.jobs(apiKey),
    enabled: Boolean(apiKey),
    retry: false,
  });
  if (inv.isLoading) return <LoadingRows />;
  if (inv.isError) return <QueryError error={inv.error} />;
  const i = inv.data!;
  const related = jobs.data?.items.filter((x) => x.invoice_id === id) ?? [];
  return (
    <>
      <div className="detail-breadcrumb">
        <Link to="/app/invoices">
          <ChevronLeft size={14} /> Invoices
        </Link>
        <span>/ {i.reference_number}</span>
      </div>
      <div className="invoice-detail-head">
        <div>
          <span className="eyebrow">INVOICE DETAIL</span>
          <h1>{i.reference_number}</h1>
          <p>
            {i.buyer.name} · Created {formatDate(i.created_at)}
          </p>
        </div>
        <StatusPill value={i.processing_status} />
      </div>
      {(location.state as { created?: boolean } | null)?.created && (
        <div className="success-note">
          <Check /> Invoice recorded. The worker processes the queued provider
          submission separately.
        </div>
      )}
      <div className="detail-layout">
        <div className="detail-main">
          <section className="panel detail-summary">
            <div className="panel-title">
              <div>
                <span className="eyebrow">OVERVIEW</span>
                <h2>Invoice information</h2>
              </div>
              <span className="detail-total">{formatMoney(i)}</span>
            </div>
            <div className="party-grid">
              <div>
                <small>SELLER</small>
                <b>{i.seller.name}</b>
                <span>{i.seller.email || "No email provided"}</span>
              </div>
              <div>
                <small>BUYER</small>
                <b>{i.buyer.name}</b>
                <span>{i.buyer.email || "No email provided"}</span>
              </div>
            </div>
            <div className="table-scroll">
              <table className="data-table detail-lines">
                <thead>
                  <tr>
                    <th>DESCRIPTION</th>
                    <th>QTY</th>
                    <th>UNIT</th>
                    <th>TAX</th>
                    <th>TOTAL</th>
                  </tr>
                </thead>
                <tbody>
                  {i.line_items.map((l, n) => (
                    <tr key={n}>
                      <td>{l.description}</td>
                      <td>{l.quantity}</td>
                      <td>{l.unit_price}</td>
                      <td>{l.tax_amount}</td>
                      <td>
                        {centsText(calculateCents([l]) ?? 0n)} {i.currency}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="detail-meta">
              <span>
                Issue date <b>{i.issue_date}</b>
              </span>
              <span>
                Provider result <b>{i.status}</b>
              </span>
              <span>
                Invoice ID <b>{i.id}</b>
              </span>
            </div>
          </section>
          <section className="panel timeline-panel">
            <div className="panel-title">
              <div>
                <span className="eyebrow">PERSISTED EVENTS</span>
                <h2>Processing timeline</h2>
              </div>
              <span className="live-data-tag">
                <i /> LIVE API DATA
              </span>
            </div>
            {events.isLoading ? (
              <LoadingRows />
            ) : events.isError ? (
              <QueryError error={events.error} />
            ) : events.data?.items.length ? (
              <div className="timeline">
                {events.data.items.map((e) => (
                  <article className="timeline-item" key={e.id}>
                    <span className="timeline-mark">
                      <Check size={13} />
                    </span>
                    <div>
                      <b>{e.event_type.replaceAll(".", " · ")}</b>
                      <p>
                        {e.from_state ? `${e.from_state} → ` : ""}
                        {e.to_state ?? "Event recorded"} · {e.actor_type}
                      </p>
                      <small>
                        {formatDate(e.occurred_at)} · correlation{" "}
                        {e.correlation_id.slice(0, 8)}…
                      </small>
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <div className="empty-inline">
                No persisted audit events are available yet.
              </div>
            )}
          </section>
        </div>
        <aside className="detail-side">
          <section className="panel detail-jobs">
            <span className="eyebrow">PROCESSING JOBS</span>
            <h2>Queue activity</h2>
            {related.length ? (
              related.map((j) => (
                <div className="related-job" key={j.id}>
                  <StatusPill value={j.status} />
                  <b>{j.job_type}</b>
                  <small>
                    {j.attempt_count} of {j.max_attempts} attempts
                  </small>
                  <Link to={`/app/jobs/${j.id}`}>
                    View job <ArrowRight size={13} />
                  </Link>
                </div>
              ))
            ) : (
              <div className="empty-inline">
                No matching job is on the current page.
              </div>
            )}
          </section>
          <section className="panel safety-panel">
            <ShieldAlert />
            <b>Safe next step</b>
            <p>
              {i.processing_status === "manual_review"
                ? "This invoice needs operator review before further action."
                : i.processing_status === "accepted"
                  ? "Provider acceptance is confirmed. Avoid another submission."
                  : "The durable worker manages transient retries. Check the job and provider status before taking action."}
            </p>
          </section>
        </aside>
      </div>
    </>
  );
}

export function JobsPage() {
  const { apiKey } = useSession();
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["jobs", apiKey, page, status],
    queryFn: () => api.jobs(apiKey, page, status || undefined),
    enabled: Boolean(apiKey),
    refetchInterval: 10000,
    retry: false,
  });
  return (
    <>
      <PageTitle
        eyebrow="OPERATIONS"
        title="Processing jobs"
        description="Inspect durable job state, worker ownership and the last recorded outcome."
      />
      <section className="panel data-panel">
        <TableToolbar>
          <label className="filter-select">
            <Filter />
            <select
              aria-label="Filter jobs by status"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              {[
                "pending",
                "processing",
                "retry_scheduled",
                "completed",
                "dead_lettered",
                "manual_review",
              ].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
          <span className="result-count">
            {q.data?.total ?? 0} jobs · refreshes every 10s
          </span>
          <button className="toolbar-btn" onClick={() => q.refetch()}>
            <RefreshCw size={14} /> Refresh
          </button>
        </TableToolbar>
        {q.isLoading ? (
          <LoadingRows />
        ) : q.isError ? (
          <QueryError error={q.error} />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>JOB</th>
                  <th>INVOICE</th>
                  <th>STATUS</th>
                  <th>ATTEMPTS</th>
                  <th>SCHEDULED</th>
                  <th>EXECUTION</th>
                </tr>
              </thead>
              <tbody>
                {q.data?.items.map((j) => (
                  <tr key={j.id}>
                    <td>
                      <Link
                        className="row-primary mono"
                        to={`/app/jobs/${j.id}`}
                      >
                        {j.id.slice(0, 8)}…
                      </Link>
                      <small className="row-sub">fence {j.fencing_token}</small>
                    </td>
                    <td>
                      <Link to={`/app/invoices/${j.invoice_id}`}>
                        {j.invoice_id.slice(0, 8)}…
                      </Link>
                    </td>
                    <td>
                      <StatusPill value={j.status} />
                    </td>
                    <td>
                      {j.attempt_count} / {j.max_attempts}
                    </td>
                    <td className="muted-cell">{formatDate(j.scheduled_at)}</td>
                    <td>{j.execution_stage}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!q.data?.items.length && (
              <div className="empty-inline">No jobs match this filter.</div>
            )}
          </div>
        )}
        {q.data && (
          <div className="pagination">
            <span>
              Page {q.data.page} of {Math.max(1, Math.ceil(q.data.total / 20))}{" "}
              · {q.data.total} jobs
            </span>
            <div>
              <button
                disabled={page <= 1}
                onClick={() => setPage((x) => x - 1)}
              >
                <ChevronLeft size={15} /> Previous
              </button>
              <button
                disabled={page * 20 >= q.data.total}
                onClick={() => setPage((x) => x + 1)}
              >
                Next <ChevronRight size={15} />
              </button>
            </div>
          </div>
        )}
      </section>
    </>
  );
}
export function JobDetailPage() {
  const { id = "" } = useParams();
  const { apiKey } = useSession();
  const q = useQuery({
    queryKey: ["job", apiKey, id],
    queryFn: () => api.job(apiKey, id),
    enabled: Boolean(apiKey && id),
    retry: false,
  });
  if (q.isLoading) return <LoadingRows />;
  if (q.isError) return <QueryError error={q.error} />;
  const j = q.data!;
  return (
    <>
      <div className="detail-breadcrumb">
        <Link to="/app/jobs">
          <ChevronLeft size={14} /> Processing jobs
        </Link>
        <span>/ {j.id.slice(0, 8)}</span>
      </div>
      <div className="invoice-detail-head">
        <div>
          <span className="eyebrow">DURABLE PROCESSING JOB</span>
          <h1>{j.job_type}</h1>
          <p>
            Job {j.id} · created {formatDate(j.created_at)}
          </p>
        </div>
        <StatusPill value={j.status} />
      </div>
      <div className="job-detail-grid">
        <section className="panel job-properties">
          <h2>Execution details</h2>
          {[
            ["Invoice", j.invoice_id],
            ["Attempt count", `${j.attempt_count} / ${j.max_attempts}`],
            ["Execution stage", j.execution_stage],
            ["Worker ID", j.worker_id ?? "Not currently claimed"],
            [
              "Lease expires",
              j.lease_expires_at
                ? formatDate(j.lease_expires_at)
                : "No active lease",
            ],
            ["Fencing token", j.fencing_token],
            ["Safe to retry", j.safe_to_retry ? "Yes" : "No"],
            ["Recovery count", j.recovery_count],
            ["Scheduled at", formatDate(j.scheduled_at)],
          ].map(([k, v]) => (
            <div className="property-row" key={k}>
              <span>{k}</span>
              <b>{v}</b>
            </div>
          ))}
          {j.last_error_category && (
            <div className="job-error">
              <AlertTriangle />
              <div>
                <b>{j.last_error_category}</b>
                <p>{j.last_error_details}</p>
              </div>
            </div>
          )}
        </section>
        <section className="panel job-next">
          <span className="eyebrow">NEXT ACTION</span>
          <h2>Read the persisted state first.</h2>
          <p>
            InvoiceGuard does not issue blind provider resubmissions. Recovery
            is available only for eligible states and only in development or
            test.
          </p>
          <Link
            to={`/app/invoices/${j.invoice_id}`}
            className="button button-secondary"
          >
            Open invoice <ArrowRight size={14} />
          </Link>
        </section>
      </div>
    </>
  );
}

export function RecoveryPage() {
  const { apiKey } = useSession();
  const q = useQuery({
    queryKey: ["failed-jobs", apiKey],
    queryFn: () => api.failedJobs(apiKey),
    enabled: Boolean(apiKey),
    retry: false,
  });
  const [notice, setNotice] = useState("");
  const rec = useMutation({
    mutationFn: ({
      id,
      action,
    }: {
      id: string;
      action: "retry" | "reconcile";
    }) => api.recover(apiKey, id, action),
    onSuccess: () => {
      setNotice(
        "Recovery request accepted by the backend. Refreshing the persisted job list.",
      );
      q.refetch();
    },
  });
  return (
    <>
      <PageTitle
        eyebrow="OPERATOR WORKFLOW"
        title="Recovery center"
        description="Review dead-letter and manual-review work. Actions are state checked by the backend and restricted to development/test."
      />
      <div className="recovery-callout">
        <ShieldAlert />
        <div>
          <b>Review before recovery</b>
          <p>
            An uncertain provider result must be reconciled before another
            submission. The API remains the authority for whether an action is
            safe.
          </p>
        </div>
      </div>
      {notice && (
        <div className="success-note">
          <Check />
          {notice}
        </div>
      )}
      <section className="panel data-panel">
        <TableToolbar>
          <span className="result-count">
            {q.data?.total ?? 0} failed or review jobs · real API data
          </span>
          <button className="toolbar-btn" onClick={() => q.refetch()}>
            <RefreshCw size={14} /> Refresh
          </button>
        </TableToolbar>
        {q.isLoading ? (
          <LoadingRows />
        ) : q.isError ? (
          <QueryError error={q.error} />
        ) : q.data?.items.length ? (
          <div className="recovery-list">
            {q.data.items.map((j) => (
              <article key={j.id} className="recovery-item">
                <div className="recovery-item-main">
                  <span
                    className={`recovery-mark ${j.status === "manual_review" ? "mark-amber" : ""}`}
                  >
                    {j.status === "manual_review" ? <AlertTriangle /> : <X />}
                  </span>
                  <div>
                    <div className="recovery-item-title">
                      <Link to={`/app/invoices/${j.invoice_id}`}>
                        Invoice {j.invoice_id.slice(0, 8)}…
                      </Link>
                      <StatusPill value={j.status} />
                    </div>
                    <p>
                      {j.last_error_category ?? "No error category recorded"} ·{" "}
                      {j.last_error_details ??
                        "Review the invoice and its provider status."}
                    </p>
                    <small>
                      {j.attempt_count} attempts · updated{" "}
                      {formatDate(j.updated_at)}
                    </small>
                  </div>
                </div>
                <div className="recovery-actions">
                  <button
                    className="button button-secondary"
                    onClick={() =>
                      rec.mutate({ id: j.invoice_id, action: "reconcile" })
                    }
                    disabled={rec.isPending || j.status !== "manual_review"}
                  >
                    Reconcile status
                  </button>
                  <button
                    className="button button-primary"
                    onClick={() =>
                      rec.mutate({ id: j.invoice_id, action: "retry" })
                    }
                    disabled={
                      rec.isPending ||
                      j.status !== "dead_lettered" ||
                      !j.safe_to_retry
                    }
                  >
                    Retry safe job
                  </button>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-table">
            <span>
              <ShieldCheck />
            </span>
            <b>Nothing needs recovery</b>
            <p>
              Failed jobs and items requiring manual review will appear here
              from the backend.
            </p>
          </div>
        )}
        {rec.isError && <QueryError error={rec.error} />}
      </section>
    </>
  );
}

export function MetricsPage() {
  const { apiKey } = useSession();
  const q = useQuery({
    queryKey: ["metrics", apiKey],
    queryFn: () => api.metrics(apiKey),
    enabled: Boolean(apiKey),
    refetchInterval: 15000,
    retry: false,
  });
  const workers = useQuery({
    queryKey: ["worker-health", apiKey],
    queryFn: () => api.workerHealth(apiKey),
    enabled: Boolean(apiKey),
    refetchInterval: 15000,
    retry: false,
  });
  return (
    <>
      <PageTitle
        eyebrow="OBSERVABILITY"
        title="Operational metrics"
        description="Tenant-scoped queue counts and persisted completion durations from the backend."
        action={
          <button className="toolbar-btn" onClick={() => q.refetch()}>
            <RefreshCw size={14} /> Refresh
          </button>
        }
      />
      {q.isLoading ? (
        <LoadingRows />
      ) : q.isError ? (
        <QueryError error={q.error} />
      ) : (
        <MetricsBoard
          data={q.data!}
          workers={workers.data}
          workerError={workers.error}
        />
      )}
    </>
  );
}
function MetricsBoard({
  data: m,
  workers,
  workerError,
}: {
  data: Metrics;
  workers?: WorkerHealth;
  workerError: unknown;
}) {
  const values = [
    ["Ready queue", m.queue_depth_ready, "Pending + retry scheduled"],
    ["Processing", m.processing, "Claimed jobs"],
    ["Dead letter", m.dead_lettered, "Exhausted retry policy"],
    ["Manual review", m.manual_review, "Operator attention"],
    ["Completed", m.completed, "Persisted jobs · 24 hours"],
    ["Total attempts", m.attempts_total, "All tenant jobs"],
  ];
  return (
    <>
      <div className="metric-grid metrics-grid">
        {values.map(([name, value, sub], i) => (
          <article className="metric-card" key={name as string}>
            <span className="metric-card-icon">
              {
                [
                  <Activity />,
                  <RefreshCw />,
                  <AlertTriangle />,
                  <ShieldAlert />,
                  <Check />,
                  <ArrowDownRight />,
                ][i]
              }
            </span>
            <small>{name}</small>
            <b>{value}</b>
            <span>{sub}</span>
          </article>
        ))}
      </div>
      <div className="metric-detail-grid">
        <section className="panel duration-panel">
          <span className="eyebrow">COMPLETED JOB DURATION · LAST 24H</span>
          <h2>Time from job creation to completion</h2>
          <div className="duration-values">
            <div>
              <small>P50</small>
              <b>
                {m.completed_duration_p50_seconds_24h === null
                  ? "—"
                  : `${m.completed_duration_p50_seconds_24h.toFixed(2)}s`}
              </b>
            </div>
            <div>
              <small>P95</small>
              <b>
                {m.completed_duration_p95_seconds_24h === null
                  ? "—"
                  : `${m.completed_duration_p95_seconds_24h.toFixed(2)}s`}
              </b>
            </div>
          </div>
          <p>
            These are database-derived duration percentiles. Empty values mean
            no completed jobs in the measurement window.
          </p>
        </section>
        <section className="panel duration-panel">
          <span className="eyebrow">QUEUE WAIT</span>
          <h2>Oldest ready job</h2>
          <div className="duration-values">
            <div>
              <small>AGE</small>
              <b>
                {m.oldest_ready_job_age_seconds === null
                  ? "—"
                  : `${m.oldest_ready_job_age_seconds.toFixed(1)}s`}
              </b>
            </div>
          </div>
          <p>
            Queue counts and age refresh every 15 seconds while this view is
            open. Values describe this authenticated tenant only.
          </p>
        </section>
      </div>
      <section className="panel worker-health-panel">
        <div className="panel-title">
          <div>
            <span className="eyebrow">WORKER HEARTBEATS</span>
            <h2>Worker health</h2>
          </div>
          {workers && <StatusPill value={workers.status} />}
        </div>
        {workerError ? (
          <QueryError error={workerError} />
        ) : workers ? (
          <>
            <div className="worker-summary">
              <span>
                Healthy <b>{workers.healthy_worker_count}</b>
              </span>
              <span>
                Total <b>{workers.worker_count}</b>
              </span>
              <small>
                Stale after {workers.heartbeat_stale_after_seconds}s
              </small>
            </div>
            {workers.items.map((worker) => (
              <div className="worker-row" key={worker.worker_id}>
                <i
                  className={worker.healthy ? "worker-healthy" : "worker-stale"}
                />
                <code>{worker.worker_id}</code>
                <span>{worker.status}</span>
                <small>
                  heartbeat {worker.heartbeat_age_seconds.toFixed(1)}s ago
                </small>
              </div>
            ))}
            {!workers.items.length && (
              <p className="empty-inline">
                No worker heartbeat has been recorded.
              </p>
            )}
          </>
        ) : (
          <p className="empty-inline">Loading worker heartbeat data…</p>
        )}
      </section>
      <p className="metric-provenance">
        Source: <code>GET /api/v1/metrics</code> · scope <code>ops:read</code> ·
        no synthetic rates are used.
      </p>
    </>
  );
}

export function WebhooksPage() {
  return (
    <>
      <PageTitle
        eyebrow="INTEGRATION EVENTS"
        title="Webhook explorer"
        description="The inbox is durable and processed by the worker. A tenant-scoped inbox listing API is not currently implemented."
      />
      <div className="unsupported-card">
        <span className="unsupported-icon">
          <Webhook />
        </span>
        <span className="eyebrow">BACKEND CAPABILITY BOUNDARY</span>
        <h2>
          Inbox processing exists.
          <br />
          Event browsing does not yet.
        </h2>
        <p>
          Signed callbacks are verified, deduplicated and applied from the
          durable inbox. The current API exposes no tenant-scoped webhook event
          list, so this workspace does not invent or infer event records.
        </p>
        <div className="unsupported-details">
          <div>
            <Check /> Signature verification
          </div>
          <div>
            <Check /> Durable inbox + dedupe
          </div>
          <div>
            <Check /> Worker processing + audit
          </div>
          <div>
            <X /> Inbox browsing endpoint
          </div>
        </div>
        <Link to="/security" className="text-link">
          Read the webhook security notes <ArrowRight size={14} />
        </Link>
      </div>
    </>
  );
}

export function AuditPage() {
  const { apiKey } = useSession();
  const invoices = useQuery({
    queryKey: ["invoices", apiKey, 1],
    queryFn: () => api.invoices(apiKey),
    enabled: Boolean(apiKey),
    retry: false,
  });
  const [selected, setSelected] = useState("");
  const events = useQuery({
    queryKey: ["events", apiKey, selected],
    queryFn: () => api.events(apiKey, selected),
    enabled: Boolean(apiKey && selected),
    retry: false,
  });
  return (
    <>
      <PageTitle
        eyebrow="AUDIT HISTORY"
        title="Audit log"
        description="Audit history is exposed per invoice. Choose a persisted invoice to inspect its event sequence."
      />
      <section className="panel data-panel">
        <TableToolbar>
          <label className="filter-select">
            <ClipboardList />
            <select
              value={selected}
              aria-label="Choose an invoice for audit history"
              onChange={(e) => setSelected(e.target.value)}
            >
              <option value="">Select an invoice</option>
              {invoices.data?.items.map((i) => (
                <option value={i.id} key={i.id}>
                  {i.reference_number} · {i.buyer.name}
                </option>
              ))}
            </select>
          </label>
          {selected && (
            <Link className="text-link" to={`/app/invoices/${selected}`}>
              Open invoice <ArrowUpRight size={14} />
            </Link>
          )}
        </TableToolbar>
        {invoices.isError ? (
          <QueryError error={invoices.error} />
        ) : !selected ? (
          <div className="empty-inline">
            Select an invoice to fetch its actual persisted audit events.
          </div>
        ) : events.isLoading ? (
          <LoadingRows />
        ) : events.isError ? (
          <QueryError error={events.error} />
        ) : events.data?.items.length ? (
          <div className="audit-table">
            {events.data.items.map((e) => (
              <div className="audit-row" key={e.id}>
                <span className="audit-time">{formatDate(e.occurred_at)}</span>
                <b>{e.event_type}</b>
                <span>
                  {e.from_state ?? "—"}
                  {e.to_state ? ` → ${e.to_state}` : ""}
                </span>
                <span>{e.actor_type}</span>
                <code>{e.correlation_id.slice(0, 8)}…</code>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-inline">
            No events recorded for this invoice.
          </div>
        )}
      </section>
    </>
  );
}
