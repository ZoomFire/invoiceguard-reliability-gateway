import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  CircleDollarSign,
  Clock3,
  Copy,
  Fingerprint,
  GitBranch,
  LockKeyhole,
  RotateCw,
  ShieldCheck,
  Sparkles,
  Webhook,
  Workflow,
  Layers3,
} from "lucide-react";

const flowNodes = [
  "Your system",
  "InvoiceGuard",
  "Durable queue",
  "Worker",
  "Provider",
];
const flowText = [
  [
    "Your system sends one clear intent.",
    "Submit through the existing REST API.",
  ],
  [
    "One key keeps retries safe.",
    "PostgreSQL scopes an idempotency claim to the tenant.",
  ],
  [
    "The request and work commit together.",
    "A durable job survives process restarts.",
  ],
  [
    "A worker handles provider communication.",
    "Leases and fencing protect job ownership.",
  ],
  [
    "A local simulator makes outcomes observable.",
    "No live provider credentials or real transactions.",
  ],
];
export function HomePage() {
  const [active, setActive] = useState(1);
  const icon = [
    <Workflow />,
    <Fingerprint />,
    <Layers3 />,
    <Activity />,
    <CircleDollarSign />,
  ];
  return (
    <>
      <section className="hero-section">
        <div className="hero-backdrop" />
        <div className="hero-container">
          <div className="hero-copy">
            <div className="announcement">
              <span className="announce-dot" /> Reliability for every invoice{" "}
              <ChevronRight size={13} />
            </div>
            <h1>
              Invoices move.
              <br />
              <span>Failures don’t.</span>
            </h1>
            <p className="hero-lead">
              A reliable layer between your application and e-invoicing
              providers. Prevent duplicate submissions, recover from timeouts
              and see every transaction clearly.
            </p>
            <div className="hero-buttons">
              <Link to="/playground" className="button button-primary">
                Explore the live playground <ArrowRight size={16} />
              </Link>
              <Link to="/developers" className="button button-secondary">
                Read the docs <ArrowUpRight size={15} />
              </Link>
            </div>
            <div className="hero-proof">
              <span>
                <ShieldCheck /> Durable by design
              </span>
              <span>
                <LockKeyhole /> Tenant isolated
              </span>
              <span>
                <Activity /> Observable
              </span>
            </div>
          </div>
          <div className="hero-product">
            <div className="product-window">
              <div className="window-top">
                <div className="window-dots">
                  <i />
                  <i />
                  <i />
                </div>
                <span>
                  INVOICE FLOW <b>ILLUSTRATIVE</b>
                </span>
                <span className="window-status">
                  <i /> Local demo
                </span>
              </div>
              <div className="flow-overview">
                <div className="flow-caption">
                  <span>PROCESSING PIPELINE</span>
                  <span>
                    Explore a component <ArrowDown />
                  </span>
                </div>
                <div className="flow-rail">
                  {flowNodes.map((name, i) => (
                    <div
                      className={`flow-node ${active === i ? "node-active" : ""}`}
                      key={name}
                    >
                      <button
                        onMouseEnter={() => setActive(i)}
                        onFocus={() => setActive(i)}
                        onClick={() => setActive(i)}
                        aria-label={`Inspect ${name}`}
                      >
                        {icon[i]}
                      </button>
                      {i < 4 && (
                        <div className="flow-connector">
                          <i />
                        </div>
                      )}
                      <strong>{name}</strong>
                      <small>
                        {
                          [
                            "Request",
                            "Idempotency",
                            "PostgreSQL",
                            "Retry safely",
                            "Local mock",
                          ][i]
                        }
                      </small>
                    </div>
                  ))}
                </div>
                <div className="flow-detail">
                  <span className="detail-mark">
                    <Check />
                  </span>
                  <div>
                    <strong>{flowText[active][0]}</strong>
                    <p>{flowText[active][1]}</p>
                  </div>
                  <span className="detail-index">0{active + 1}</span>
                </div>
                <div className="window-bottom">
                  <span>
                    <i /> System overview
                  </span>
                  <span>Conceptual architecture · Not live telemetry</span>
                </div>
              </div>
            </div>
            <div className="hero-floating-card">
              <span className="float-icon">
                <Fingerprint />
              </span>
              <span>
                <b>Same request intent</b>
                <small>One durable invoice record</small>
              </span>
              <Check className="float-ok" />
            </div>
          </div>
        </div>
        <a className="scroll-cue" href="#reliability">
          <span /> Scroll to explore
        </a>
      </section>
      <section id="reliability" className="trust-strip">
        <div className="container trust-inner">
          <span>BUILT AROUND THE MOMENTS THAT MATTER</span>
          <div>
            <ShieldCheck /> Duplicate protection
          </div>
          <div>
            <RotateCw /> Safe recovery
          </div>
          <div>
            <Webhook /> Signed webhooks
          </div>
          <div>
            <Activity /> Operational clarity
          </div>
        </div>
      </section>
      <section className="section section-problem">
        <div className="container">
          <div className="section-heading split-heading">
            <div>
              <span className="eyebrow">
                The hard part is what happens next
              </span>
              <h2>
                Payments fail.
                <br />
                <em>Invoices still need answers.</em>
              </h2>
            </div>
            <p>
              Timeouts leave you guessing. Retried requests create risk.
              Provider events arrive more than once. InvoiceGuard gives each
              state a dependable place to land.
            </p>
          </div>
          <div className="problem-grid">
            <article className="problem-card problem-red">
              <span className="problem-number">01 / AMBIGUOUS OUTCOME</span>
              <div className="problem-visual timeout-visual">
                <div className="timeout-request">
                  <span className="mini-square">↑</span>
                  <div>
                    <b>POST /invoice</b>
                    <small>Request sent to provider</small>
                  </div>
                  <div className="pulse-bars">
                    <i />
                    <i />
                    <i />
                  </div>
                </div>
                <div className="timeout-branch">
                  <span />
                  <b>Gateway timed out</b>
                  <small>Accepted? Still unknown.</small>
                </div>
                <div className="timeout-choices">
                  <span>Retry blindly</span>
                  <span>Wait and hope</span>
                </div>
              </div>
              <h3>One timeout. Two dangerous guesses.</h3>
              <p>
                A lost response doesn’t tell you whether the provider saved the
                invoice.
              </p>
            </article>
            <article className="problem-card problem-green">
              <span className="problem-number">02 / CONTROLLED RECOVERY</span>
              <div className="problem-visual recovery-visual">
                {[
                  ["Intent recorded", "Stable external reference"],
                  ["Outcome reconciled", "Query before another write"],
                  ["Invoice confirmed", "Audit trail updated"],
                ].map(([t, d], i) => (
                  <div className="recover-row" key={t}>
                    <span
                      className={`recover-step ${i < 2 ? "is-done" : "is-current"}`}
                    >
                      {i < 2 ? <Check /> : <Activity />}
                    </span>
                    <div>
                      <b>{t}</b>
                      <small>{d}</small>
                    </div>
                    <span className="recover-state">
                      {["SAVED", "FOUND", "CLEAR"][i]}
                    </span>
                  </div>
                ))}
              </div>
              <h3>Recover with evidence, not a guess.</h3>
              <p>
                Durable jobs, provider lookups and an append-only event trail
                make uncertainty visible.
              </p>
            </article>
          </div>
        </div>
      </section>
      <FeatureSections />
      <ArchitectureSection />
      <DeveloperTeaser />
      <section className="final-cta">
        <div className="container final-cta-inner">
          <div>
            <span className="eyebrow">A little less uncertainty</span>
            <h2>
              Make the next invoice
              <br />
              easier to trust.
            </h2>
            <p>
              Explore a real local workflow or connect your API key to inspect
              your workspace.
            </p>
          </div>
          <div className="cta-actions">
            <Link to="/playground" className="button button-light">
              Try the playground <ArrowRight />
            </Link>
            <Link to="/app" className="cta-workspace">
              Open workspace <ArrowRight />
            </Link>
          </div>
          <div className="cta-grid-art" />
        </div>
      </section>
    </>
  );
}

export function ProductPage() {
  return (
    <PageHero
      eyebrow="PRODUCT"
      title={
        <>
          A steadier path
          <br />
          <span>for every invoice.</span>
        </>
      }
      lead="InvoiceGuard is an independent e-invoicing reliability gateway. It makes retries deliberate, work durable and provider outcomes easier to understand."
      action={
        <Link className="button button-primary" to="/playground">
          Explore a real workflow <ArrowRight size={15} />
        </Link>
      }
    >
      <div className="product-capabilities">
        {[
          [
            "01",
            "Protect the request",
            "Tenant-scoped idempotency makes the same intent safe to replay.",
          ],
          [
            "02",
            "Commit durable work",
            "Invoice state, submission intent and queue job persist together.",
          ],
          [
            "03",
            "Handle uncertainty",
            "Reconcile provider status before another external write.",
          ],
          [
            "04",
            "Understand the result",
            "Follow persisted jobs, events and state transitions.",
          ],
        ].map(([n, t, d]) => (
          <article key={n}>
            <small>{n}</small>
            <div>
              <h3>{t}</h3>
              <p>{d}</p>
            </div>
            <ArrowUpRight />
          </article>
        ))}
      </div>
    </PageHero>
  );
}

export function HowItWorksPage() {
  const [step, setStep] = useState(0);
  const steps = [
    [
      "Submit",
      "Your app sends a validated invoice and a stable Idempotency-Key.",
    ],
    [
      "Validate",
      "The API checks schema and calculates the demo total with decimal-safe rules.",
    ],
    [
      "Claim intent",
      "PostgreSQL creates or replays the tenant-scoped request claim.",
    ],
    [
      "Persist",
      "Invoice, provider submission, job and audit event commit atomically.",
    ],
    ["Claim work", "A worker leases the durable job with a fencing token."],
    [
      "Call provider",
      "Only the separate worker process contacts the local mock provider.",
    ],
    [
      "Handle outcome",
      "Clear success completes; ambiguous outcomes schedule reconciliation.",
    ],
    [
      "Retry safely",
      "Transient errors use bounded retry and persisted schedule.",
    ],
    ["Reconcile", "The provider is queried by stable external reference."],
    [
      "Receive webhook",
      "Exact raw bytes are verified and events enter a durable inbox.",
    ],
    [
      "Update state",
      "The worker applies newer valid state transitions transactionally.",
    ],
    ["Audit", "Tenant-scoped events explain what happened and when."],
  ];
  return (
    <PageHero
      eyebrow="HOW IT WORKS"
      title={
        <>
          From first request
          <br />
          <span>to final answer.</span>
        </>
      }
      lead="Explore the actual system path, one boundary at a time. The diagram shows intended behavior; your local API and worker make the real decisions."
      action={
        <Link className="button button-primary" to="/playground">
          Run a local example <ArrowRight size={15} />
        </Link>
      }
    >
      <div className="steps-layout">
        <div
          className="steps-list"
          role="tablist"
          aria-label="Invoice processing steps"
        >
          {steps.map(([name], i) => (
            <button
              key={name}
              onClick={() => setStep(i)}
              role="tab"
              aria-selected={step === i}
              className={step === i ? "step-selected" : ""}
            >
              <span>{String(i + 1).padStart(2, "0")}</span>
              {name}
              {step === i && <ChevronRight size={15} />}
            </button>
          ))}
        </div>
        <article className="step-detail">
          <span className="eyebrow">
            STEP {String(step + 1).padStart(2, "0")} / 12
          </span>
          <h3>{steps[step][0]}</h3>
          <p>{steps[step][1]}</p>
          <div className="step-code">
            <code>
              {
                [
                  "POST /api/v1/invoices",
                  "InvoiceCreate → Pydantic",
                  "UNIQUE (tenant, operation, key)",
                  "BEGIN → invoice + job + audit → COMMIT",
                  "SKIP LOCKED · lease · fencing token",
                  "Worker → loopback mock provider",
                  "accepted | rejected | uncertain",
                  "Retry-After + bounded backoff",
                  "GET provider invoice by reference",
                  "HMAC-SHA256 · raw bytes · inbox",
                  "row lock · revision check · commit",
                  "GET /invoices/{id}/events",
                ][step]
              }
            </code>
            <span>IMPLEMENTED</span>
          </div>
          <div className="step-pager">
            <button disabled={step === 0} onClick={() => setStep((x) => x - 1)}>
              Previous
            </button>
            <button
              disabled={step === 11}
              onClick={() => setStep((x) => x + 1)}
            >
              Next step <ArrowRight size={14} />
            </button>
          </div>
        </article>
      </div>
    </PageHero>
  );
}

function FeatureSections() {
  const features = [
    [
      "01",
      <Fingerprint />,
      "Idempotent by design",
      "A tenant-scoped key and request fingerprint keep a retried create from making a second invoice.",
      "PostgreSQL unique claim",
    ],
    [
      "02",
      <Workflow />,
      "Work that survives",
      "The API commits a durable job with the invoice. Independent workers lease and process it.",
      "SKIP LOCKED + fencing",
    ],
    [
      "03",
      <RotateCw />,
      "Retry with context",
      "Transient failures follow bounded backoff. An uncertain provider outcome is reconciled first.",
      "No blind resubmission",
    ],
    [
      "04",
      <Webhook />,
      "Webhooks with proof",
      "The mock receiver verifies timestamp, event ID and exact request bytes before enqueueing.",
      "Durable inbox",
    ],
    [
      "05",
      <Clock3 />,
      "A readable history",
      "State transitions create append-only audit events with actor and correlation context.",
      "Tenant-scoped history",
    ],
    [
      "06",
      <Activity />,
      "Operational visibility",
      "Queue counts, completion durations and worker heartbeats are persisted and permission scoped.",
      "Live API metrics",
    ],
  ];
  return (
    <section className="section feature-band">
      <div className="container">
        <div className="feature-grid">
          {features.map(([n, icon, title, text, tag]) => (
            <article className="feature-card" key={n as string}>
              <div className="feature-card-top">
                <span>{icon}</span>
                <small>{n}</small>
              </div>
              <h3>{title}</h3>
              <p>{text}</p>
              <span className="feature-tag">
                <Check size={12} />
                {tag}
              </span>
            </article>
          ))}
        </div>
        <p className="feature-footnote">
          InvoiceGuard is an independent portfolio project. It does not connect
          to a real e-invoicing provider or claim regulatory compliance.
        </p>
      </div>
    </section>
  );
}
export function FeaturesPage() {
  return (
    <PageHero
      eyebrow="CAPABILITIES"
      title={
        <>
          Small safeguards.
          <br />
          <span>Clearer outcomes.</span>
        </>
      }
      lead="Each reliability feature protects a particular boundary in invoice processing. Explore the design and see what the current implementation supports."
      action={
        <Link className="button button-primary" to="/how-it-works">
          Explore the architecture <ArrowRight size={15} />
        </Link>
      }
    >
      <FeatureSections />
    </PageHero>
  );
}

function ArchitectureSection() {
  const [selected, setSelected] = useState("API");
  const nodes = ["Your app", "API", "PostgreSQL", "Worker", "Mock provider"];
  const desc: Record<string, string> = {
    "Your app": "Sends an invoice with a stable idempotency key.",
    API: "Authenticates the key, validates the payload and persists the intent.",
    PostgreSQL: "Stores tenant data, queue state and audit history.",
    Worker: "Claims durable jobs and coordinates provider calls and recovery.",
    "Mock provider":
      "An independent loopback simulator, not a real external service.",
  };
  const icons = [
    <Workflow />,
    <ShieldCheck />,
    <Layers3 />,
    <Activity />,
    <CircleDollarSign />,
  ];
  return (
    <section className="section architecture-section">
      <div className="container architecture-grid">
        <div>
          <span className="eyebrow">INSIDE THE SYSTEM</span>
          <h2>
            Every piece has
            <br />a <em>clear job.</em>
          </h2>
          <p>
            Explore the flow. Select a component to learn what it owns and what
            happens at its boundary.
          </p>
          <Link to="/how-it-works" className="text-link">
            Explore all 12 steps <ArrowRight size={15} />
          </Link>
        </div>
        <div className="architecture-explorer">
          <div className="arch-label">
            LOCAL DEVELOPMENT ARCHITECTURE <span>ILLUSTRATIVE</span>
          </div>
          <div className="arch-nodes">
            {nodes.map((x, i) => (
              <div className="arch-node-wrap" key={x}>
                <button
                  className={`arch-node ${selected === x ? "arch-selected" : ""}`}
                  onClick={() => setSelected(x)}
                >
                  <span>{icons[i]}</span>
                  <b>{x}</b>
                  <small>
                    {
                      [
                        "Client",
                        "FastAPI",
                        "PostgreSQL",
                        "Separate process",
                        "Loopback HTTP",
                      ][i]
                    }
                  </small>
                </button>
                {i < 4 && (
                  <div className="arch-link">
                    <i />
                  </div>
                )}
              </div>
            ))}
          </div>
          <div className="arch-description">
            <span className="arch-index">0{nodes.indexOf(selected) + 1}</span>
            <div>
              <b>{selected}</b>
              <p>{desc[selected]}</p>
            </div>
            <span className="arch-verified">
              <Check size={13} /> Current design
            </span>
          </div>
          <div className="arch-boundary">
            <LockKeyhole size={14} /> External provider mode is disabled. No
            real invoices are sent.
          </div>
        </div>
      </div>
    </section>
  );
}

function DeveloperTeaser() {
  const [copied, setCopied] = useState(false);
  const code =
    'curl -X POST http://localhost:8000/api/v1/invoices \\\n  -H "X-API-Key: $INVOICEGUARD_API_KEY" \\\n  -H "Idempotency-Key: order-2026-041" \\\n  -H "Content-Type: application/json" \\\n  -d @examples/invoice.json';
  return (
    <section className="section developer-section">
      <div className="container developer-grid">
        <div>
          <span className="eyebrow">FOR THE PEOPLE BUILDING</span>
          <h2>
            Small surface area.
            <br />
            <em>Thoughtful defaults.</em>
          </h2>
          <p>
            Start with a typed REST API. Keep a stable idempotency key for each
            user intent. Let the worker handle provider I/O.
          </p>
          <div className="developer-points">
            <span>
              <Check /> Tenant identity comes from the API key
            </span>
            <span>
              <Check /> Decimal amounts are sent as strings
            </span>
            <span>
              <Check /> Financial POSTs are never retried automatically
            </span>
          </div>
          <Link to="/developers" className="text-link">
            Open developer guide <ArrowRight size={15} />
          </Link>
        </div>
        <div className="code-window">
          <div className="code-top">
            <div className="code-dots">
              <i />
              <i />
              <i />
            </div>
            <span>
              CREATE AN INVOICE <b>cURL</b>
            </span>
            <button
              onClick={async () => {
                if (!navigator.clipboard) return;
                await navigator.clipboard.writeText(code);
                setCopied(true);
                setTimeout(() => setCopied(false), 1500);
              }}
              aria-label="Copy example"
            >
              {copied ? <Check size={15} /> : <Copy size={15} />}{" "}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <pre>
            <code>{code}</code>
          </pre>
          <div className="code-foot">
            <span>
              <i /> API reference available
            </span>
            <a href="/docs" target="_blank" rel="noreferrer">
              OpenAPI <ArrowUpRight size={12} />
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}

export function DevelopersPage() {
  const [lang, setLang] = useState<"curl" | "python" | "javascript">("curl");
  const [copyLabel, setCopyLabel] = useState("Copy code");
  const snippets = {
    curl: `curl -X POST http://localhost:8000/api/v1/invoices \
  -H "X-API-Key: $INVOICEGUARD_API_KEY" \
  -H "Idempotency-Key: order-2026-041" \
  -H "Content-Type: application/json" \
  -d @examples/invoice.json`,
    python: `import json, os, requests
from pathlib import Path

payload = json.loads(Path("examples/invoice.json").read_text())
response = requests.post(
  "http://localhost:8000/api/v1/invoices",
  headers={"X-API-Key": os.environ["INVOICEGUARD_API_KEY"],
           "Idempotency-Key": "order-2026-041"},
  json=payload, timeout=10,
)
print(response.status_code, response.json())`,
    javascript: `import { readFileSync } from "node:fs";

const payload = JSON.parse(readFileSync("examples/invoice.json", "utf8"));
const response = await fetch("http://localhost:8000/api/v1/invoices", {
  method: "POST",
  headers: { "X-API-Key": process.env.INVOICEGUARD_API_KEY,
    "Idempotency-Key": "order-2026-041",
    "Content-Type": "application/json" },
  body: JSON.stringify(payload)
});
console.log(response.status, await response.json());`,
  };
  return (
    <PageHero
      eyebrow="DEVELOPER PORTAL"
      title={
        <>
          Build against a<br />
          <span>reliable boundary.</span>
        </>
      }
      lead="A concise guide to authenticating, creating invoices safely and understanding the queue-backed response. Examples reflect the current local API contract."
      action={
        <a
          className="button button-secondary"
          href="/docs"
          target="_blank"
          rel="noreferrer"
        >
          Open interactive Swagger <ArrowUpRight size={15} />
        </a>
      }
    >
      <div className="docs-layout">
        <aside className="docs-nav">
          <strong>QUICKSTART</strong>
          {["connect", "create", "replay", "responses", "errors"].map(
            (x, i) => (
              <a key={x} href={`#${x}`}>
                {String(i + 1).padStart(2, "0")} ·{" "}
                {
                  [
                    "Connect",
                    "Create",
                    "Replay safely",
                    "Read status",
                    "Handle errors",
                  ][i]
                }
              </a>
            ),
          )}
        </aside>
        <div className="docs-content">
          <article id="connect">
            <span className="eyebrow">01 / AUTHENTICATION</span>
            <h3>Connect a locally issued key</h3>
            <p>
              Keys are created through the local CLI and shown once. Use the
              narrowest scopes needed. Tenant identity comes from the key.
            </p>
            <pre>
              <code>
                python -m scripts.manage_api_key create --scopes
                invoices:read,invoices:write
              </code>
            </pre>
            <div className="docs-callout">
              <LockKeyhole /> Never put a privileged key in frontend source or a
              public environment variable.
            </div>
          </article>
          <article id="create">
            <span className="eyebrow">02 / CREATE</span>
            <h3>Send money as decimal strings</h3>
            <p>
              The API calculates the demo total from each rounded line extension
              plus supplied line tax. This is not jurisdictional tax logic.
            </p>
            <div className="tabs-code">
              <div className="tabs-toolbar">
                <div className="tab-list" role="tablist">
                  {(["curl", "python", "javascript"] as const).map((x) => (
                    <button
                      role="tab"
                      aria-selected={lang === x}
                      key={x}
                      onClick={() => setLang(x)}
                    >
                      {x}
                    </button>
                  ))}
                </div>
                <button
                  type="button"
                  className="copy-code-button"
                  onClick={async () => {
                    if (!navigator.clipboard) {
                      setCopyLabel("Clipboard unavailable");
                      return;
                    }
                    try {
                      await navigator.clipboard.writeText(snippets[lang]);
                      setCopyLabel("Copied");
                      window.setTimeout(() => setCopyLabel("Copy code"), 1500);
                    } catch {
                      setCopyLabel("Copy failed");
                    }
                  }}
                >
                  {copyLabel}
                </button>
              </div>
              <pre>
                <code>{snippets[lang]}</code>
              </pre>
            </div>
          </article>
          <article id="replay">
            <span className="eyebrow">03 / IDEMPOTENCY</span>
            <h3>One intent, one stable key</h3>
            <p>
              Generate and retain one key per user submission intent. Reuse the
              exact key and request body only when retrying that same intent.
            </p>
            <div className="docs-callout">
              <Fingerprint /> The browser never retries a financial POST
              automatically.
            </div>
          </article>
          <article id="responses">
            <span className="eyebrow">04 / ASYNC STATUS</span>
            <h3>Accepted means queued</h3>
            <p>
              Invoice creation returns <code>processing_status: queued</code>.
              Poll the invoice read endpoint for current state. A separate
              worker contacts the local mock provider.
            </p>
            <pre>
              <code>
                {
                  "GET /api/v1/invoices/{invoice_id}\nGET /api/v1/jobs?page=1&page_size=20"
                }
              </code>
            </pre>
            <p>Example create response body:</p>
            <pre>
              <code>{`{
  "id": "3e5a8a6f-9cb1-4a43-b4e0-f82bc50d2631",
  "reference_number": "INV-2026-041",
  "seller": { "name": "Northstar Studio", "tax_id": "DEMO-SELLER-041", "email": "billing@northstar.example" },
  "buyer": { "name": "Cedar & Co.", "tax_id": "DEMO-BUYER-009", "email": "finance@cedar.example" },
  "currency": "USD",
  "issue_date": "2026-12-09",
  "line_items": [{ "description": "Integration engineering", "quantity": "2.000", "unit_price": "125.00", "tax_amount": "12.50" }],
  "total_amount": "262.50",
  "status": "received",
  "processing_status": "queued",
  "created_at": "2026-12-09T12:00:00Z"
}`}</code>
            </pre>
          </article>
          <article id="errors">
            <span className="eyebrow">05 / ERROR HANDLING</span>
            <h3>Respect the boundary</h3>
            <div className="error-table">
              {[
                [
                  "401",
                  "Missing, revoked or invalid API key. Reconnect credentials.",
                ],
                ["403", "Key lacks the required scope."],
                [
                  "409",
                  "Key reused with a changed body or reference conflict.",
                ],
                [
                  "422",
                  "Validation failed. Correct the returned field details.",
                ],
                [
                  "503",
                  "Availability issue. Read persisted state before retrying.",
                ],
              ].map(([n, t]) => (
                <div key={n}>
                  <b>{n}</b>
                  <span>{t}</span>
                </div>
              ))}
            </div>
          </article>
        </div>
      </div>
    </PageHero>
  );
}

export function IntegrationGuidePage() {
  return (
    <PageHero
      eyebrow="INTEGRATION GUIDE"
      title={
        <>
          Connect the local
          <br />
          <span>reliability path.</span>
        </>
      }
      lead="The supported integration today is the independent loopback mock provider. Follow these steps to run the real queue-backed workflow locally."
      action={
        <a
          className="button button-secondary"
          href="/docs"
          target="_blank"
          rel="noreferrer"
        >
          Open API reference <ArrowUpRight size={15} />
        </a>
      }
    >
      <div className="integration-steps">
        {[
          [
            "01",
            "Prepare local storage",
            "Follow the repository setup to start PostgreSQL and apply Alembic migrations to the development database.",
          ],
          [
            "02",
            "Start the mock provider",
            "Run the separate loopback simulator at 127.0.0.1:8010. It has its own SQLite data and never calls Marmin.",
          ],
          [
            "03",
            "Start the API and worker",
            "Run FastAPI at 127.0.0.1:8000 and `python -m app.worker` in a separate process. The API persists queue work; the worker performs mock HTTP calls.",
          ],
          [
            "04",
            "Issue a narrow API key",
            "Use `python -m scripts.manage_api_key create --scopes invoices:read,invoices:write,jobs:read,audit:read` in development. The plaintext is displayed once.",
          ],
          [
            "05",
            "Send one request intent",
            "Use the payload in `examples/invoice.json`, an API key in X-API-Key, and a stable Idempotency-Key. Check the queue acknowledgement, then read the invoice status.",
          ],
          [
            "06",
            "Explore signed callbacks",
            "Configure local-only mock webhook settings and map a synthetic provider account. The mock sender signs exact bytes and posts to the InvoiceGuard webhook endpoint.",
          ],
        ].map(([number, title, body]) => (
          <article key={number}>
            <span>{number}</span>
            <div>
              <h3>{title}</h3>
              <p>{body}</p>
            </div>
            <Check size={16} />
          </article>
        ))}
      </div>
      <div className="integration-warning">
        <ShieldCheck />
        <div>
          <b>Provider boundary</b>
          <p>
            No live Marmin adapter, credentials, sandbox calls, production
            credentials, or regulatory payload conversion are included.
          </p>
        </div>
      </div>
    </PageHero>
  );
}

export function SecurityPage() {
  const items = [
    [
      "API keys",
      "Random one-time credentials. SHA-256 digest stored; constant-time comparison on use.",
    ],
    [
      "Scopes",
      "Separate permissions for invoice read/write, jobs, audit, metrics and recovery.",
    ],
    [
      "Tenant boundaries",
      "Tenant ID is derived from the authenticated principal and applied at repository boundaries.",
    ],
    [
      "Webhook proof",
      "HMAC-SHA256 over exact bytes, timestamp and event ID; bounded skew and payload.",
    ],
    [
      "Durable inbox",
      "Provider account mapping and unique event identity prevent duplicate inbox rows.",
    ],
    [
      "Local limits",
      "Process-local quotas reset on restart. This demo does not claim distributed rate limiting.",
    ],
  ];
  const icons = [
    <LockKeyhole />,
    <Fingerprint />,
    <GitBranch />,
    <Webhook />,
    <Layers3 />,
    <Clock3 />,
  ];
  return (
    <PageHero
      eyebrow="SECURITY & RELIABILITY"
      title={
        <>
          Security is part
          <br />
          <span>of the workflow.</span>
        </>
      }
      lead="InvoiceGuard’s local API implements key-based tenant authentication, explicit scopes and signed mock webhooks. Read the actual controls and their limits."
      action={
        <Link to="/developers" className="button button-secondary">
          Developer quickstart <ArrowRight size={15} />
        </Link>
      }
    >
      <div className="security-grid">
        {items.map(([title, text], i) => (
          <article key={title}>
            <span className="security-icon">{icons[i]}</span>
            <h3>{title}</h3>
            <p>{text}</p>
          </article>
        ))}
      </div>
      <div className="compliance-note">
        <ShieldCheck />
        <div>
          <b>Independent portfolio project</b>
          <p>
            No claim of regulatory certification, production deployment,
            customer adoption or live provider compatibility.
          </p>
        </div>
      </div>
    </PageHero>
  );
}
export function AboutPage() {
  return (
    <PageHero
      eyebrow="ABOUT INVOICEGUARD"
      title={
        <>
          Reliability is a<br />
          <span>product decision.</span>
        </>
      }
      lead="InvoiceGuard is an independent engineering portfolio project exploring the backend details that make financial workflows easier to reason about."
      action={
        <Link to="/playground" className="button button-primary">
          Explore the product <ArrowRight size={15} />
        </Link>
      }
    >
      <div className="about-block">
        <Sparkles />
        <p>
          When an external system times out, your own system should still know
          what it has promised, what it is waiting on and what a safe next step
          looks like.
        </p>
      </div>
      <p className="about-disclaimer">
        The current provider is a separate local simulator. InvoiceGuard is not
        an official Marmin product and does not claim regulatory compliance or
        production usage.
      </p>
    </PageHero>
  );
}

export function PageHero({
  eyebrow,
  title,
  lead,
  action,
  children,
}: {
  eyebrow: string;
  title: ReactNode;
  lead: string;
  action: ReactNode;
  children: ReactNode;
}) {
  return (
    <>
      <section className="page-hero">
        <div className="container page-hero-inner">
          <div>
            <span className="eyebrow">
              <i className="eyebrow-dot" />
              {eyebrow}
            </span>
            <h1>{title}</h1>
            <p>{lead}</p>
            <div className="page-hero-action">{action}</div>
          </div>
          <div className="page-hero-art">
            <div className="art-orbit orbit-a" />
            <div className="art-orbit orbit-b" />
            <div className="art-center">
              <ShieldCheck />
            </div>
            <span className="art-node node-a">
              <Fingerprint />
            </span>
            <span className="art-node node-b">
              <Webhook />
            </span>
            <span className="art-node node-c">
              <Activity />
            </span>
          </div>
        </div>
      </section>
      <div className="container page-body">{children}</div>
    </>
  );
}
