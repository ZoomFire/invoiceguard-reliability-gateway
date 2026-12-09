import { useState } from "react";
import {
  ArrowRight,
  Check,
  CircleAlert,
  Clock3,
  Fingerprint,
  LoaderCircle,
  Play,
  RotateCw,
  ShieldCheck,
  Webhook,
} from "lucide-react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api, syntheticInvoice } from "../api";
import { useSession } from "../session";
import type { Invoice } from "../types";
import { Link } from "react-router-dom";

const scenarios = [
  {
    id: "success",
    title: "A clean acceptance",
    desc: "Send a synthetic invoice through your API and let the local worker process it.",
    icon: <Check />,
    available: true,
  },
  {
    id: "duplicate",
    title: "Repeat the same intent",
    desc: "Resubmit the exact payload and idempotency key. The API should replay the original invoice.",
    icon: <Fingerprint />,
    available: true,
  },
  {
    id: "before_accept_timeout",
    title: "Timeout before acceptance",
    desc: "The local mock delays and times out before recording acceptance; the worker applies its persisted retry policy.",
    icon: <Clock3 />,
    available: true,
  },
  {
    id: "after_accept_timeout",
    title: "Acceptance, response lost",
    desc: "The mock accepts the invoice but delays its response; reconciliation checks status before another write.",
    icon: <RotateCw />,
    available: true,
  },
  {
    id: "unavailable",
    title: "Provider unavailable",
    desc: "The mock returns a temporary 503. Observe the durable retry schedule in your workspace.",
    icon: <CircleAlert />,
    available: true,
  },
  {
    id: "rate_limit",
    title: "Provider rate limit",
    desc: "The mock returns 429 with Retry-After. The worker respects the persisted retry window.",
    icon: <Clock3 />,
    available: true,
  },
  {
    id: "invalid-webhook",
    title: "Invalid webhook proof",
    desc: "Send a deliberately bad signature to the real local endpoint. The receiver should reject it.",
    icon: <Webhook />,
    available: true,
  },
  {
    id: "out-of-order",
    title: "Out-of-order event",
    desc: "The inbox processor handles stale revisions, but no user-authorized public event injection route exists.",
    icon: <Webhook />,
    available: false,
  },
];
export function PlaygroundPage() {
  const { apiKey } = useSession();
  const [scenario, setScenario] = useState("success");
  const [prior, setPrior] = useState<{
    body: ReturnType<typeof syntheticInvoice>;
    key: string;
  } | null>(null);
  const [result, setResult] = useState<Invoice | null>(null);
  const [message, setMessage] = useState("");
  const [probeStatus, setProbeStatus] = useState<number | null>(null);
  const [activity, setActivity] = useState<string[]>([]);
  const run = useMutation<
    Invoice | { probeStatus: number } | null,
    Error,
    boolean
  >({
    mutationFn: async (replay) => {
      if (!apiKey)
        throw new Error(
          "Connect an API key in Workspace → API key & settings first.",
        );
      if (scenario === "invalid-webhook") {
        const res = await api.webhookProbe();
        setProbeStatus(res.status);
        return { probeStatus: res.status };
      }
      if (replay && prior) {
        const item = await api.create(apiKey, prior.body, prior.key);
        setResult(item);
        return item;
      }
      const body = syntheticInvoice();
      const key = crypto.randomUUID();
      setPrior({ body, key });
      setActivity([
        "Synthetic invoice prepared",
        "Sent one authenticated POST request",
      ]);
      const item = await api.create(
        apiKey,
        body,
        key,
        scenario === "duplicate" ? "success" : scenario,
      );
      setActivity((v) => [
        ...v,
        "API persisted invoice and queued provider job",
      ]);
      setResult(item);
      return item;
    },
    onSuccess: (result, replay) => {
      if (result && "probeStatus" in result) {
        setMessage(
          result.probeStatus === 401
            ? "Invalid webhook signature rejected (401), as expected."
            : `The webhook endpoint returned HTTP ${result.probeStatus}; signature rejection was not confirmed.`,
        );
        return;
      }
      setMessage(
        result
          ? replay
            ? "Identical request replayed. The API returned the original invoice intent."
            : "Invoice created. Processing continues in the background worker."
          : "No invoice result was returned.",
      );
    },
    onError: (e) =>
      setMessage(e instanceof Error ? e.message : "The request failed."),
  });
  const stateQuery = useQuery({
    queryKey: ["playground-invoice", result?.id],
    queryFn: () => api.invoice(apiKey, result!.id),
    enabled: Boolean(apiKey && result?.id),
    refetchInterval: (q) =>
      [
        "accepted",
        "rejected",
        "manual_review",
        "dead_lettered",
        "validation_failed",
      ].includes(q.state.data?.processing_status ?? "")
        ? false
        : 2500,
    retry: false,
  });
  const selected = scenarios.find((x) => x.id === scenario)!;
  const live = stateQuery.data ?? result;
  return (
    <div className="playground-page">
      <div className="page-heading">
        <div>
          <span className="eyebrow">
            <i className="eyebrow-dot" /> INTERACTIVE LOCAL DEMO
          </span>
          <h1>
            Make reliability
            <br />
            <em>something you can see.</em>
          </h1>
          <p>
            These controls call the actual local InvoiceGuard API. Synthetic
            invoices only; no external provider is contacted.
          </p>
        </div>
        <div className="demo-badge">
          <span /> Local API <small>127.0.0.1:8000</small>
        </div>
      </div>
      <div className="playground-layout">
        <aside className="scenario-panel">
          <div className="panel-head">
            <div>
              <span className="eyebrow">CHOOSE A SCENARIO</span>
              <h2>What should happen?</h2>
            </div>
            <span className="synthetic-tag">SYNTHETIC</span>
          </div>
          <div
            className="scenario-list"
            role="radiogroup"
            aria-label="Choose a simulation scenario"
          >
            {scenarios.map((s) => (
              <button
                key={s.id}
                className={`scenario-option ${scenario === s.id ? "scenario-selected" : ""} ${!s.available ? "scenario-disabled" : ""}`}
                role="radio"
                aria-checked={scenario === s.id}
                onClick={() => setScenario(s.id)}
              >
                <span className="scenario-icon">{s.icon}</span>
                <span className="scenario-copy">
                  <b>{s.title}</b>
                  <small>{s.desc}</small>
                </span>
                <span className="radio-dot" />
              </button>
            ))}
          </div>
          <div className="simulation-boundary">
            <ShieldCheck size={16} />
            <span>
              Local mock scenarios only. This is not a live provider
              integration.
            </span>
          </div>
        </aside>
        <section className="simulation-stage">
          <div className="stage-toolbar">
            <span>
              <i /> REQUEST WORKSPACE
            </span>
            <span>HTTP · POST</span>
          </div>
          <div className="stage-content">
            <div className="stage-title">
              <span className="scenario-icon large">{selected.icon}</span>
              <div>
                <span className="eyebrow">
                  SCENARIO /{" "}
                  {String(scenarios.indexOf(selected) + 1).padStart(2, "0")}
                </span>
                <h2>{selected.title}</h2>
                <p>{selected.desc}</p>
              </div>
            </div>
            <div className="request-preview">
              <div>
                <span>METHOD</span>
                <b>POST</b>
              </div>
              <div>
                <span>ENDPOINT</span>
                <b>/api/v1/invoices</b>
              </div>
              <div>
                <span>AUTHORIZATION</span>
                <b>
                  {apiKey
                    ? "API key connected"
                    : "Required · configure in workspace"}
                </b>
              </div>
              <div>
                <span>IDEMPOTENCY</span>
                <b>{prior?.key ?? "Generated once per intent"}</b>
              </div>
            </div>
            {message && (
              <div
                role="status"
                className={`result-message ${run.isError ? "result-error" : "result-success"}`}
              >
                {run.isError ? <CircleAlert /> : <Check />}
                <span>{message}</span>
              </div>
            )}
            {live && (
              <div className="live-result">
                <div className="result-header">
                  <div>
                    <span className="eyebrow">PERSISTED INVOICE</span>
                    <b>{live.reference_number}</b>
                  </div>
                  <span
                    className={`status-pill status-${(stateQuery.data?.processing_status ?? live.processing_status).replaceAll("_", "-")}`}
                  >
                    <i />
                    {stateQuery.data?.processing_status ??
                      live.processing_status}
                  </span>
                </div>
                <div className="result-facts">
                  <span>
                    Invoice ID <b>{live.id}</b>
                  </span>
                  <span>
                    Total{" "}
                    <b>
                      {live.currency} {live.total_amount}
                    </b>
                  </span>
                  <span>
                    Provider state <b>{live.status}</b>
                  </span>
                </div>
                <div className="event-list">
                  {[
                    ...activity,
                    ...(stateQuery.data &&
                    stateQuery.data.processing_status !==
                      result?.processing_status
                      ? [
                          `Invoice state is now ${stateQuery.data.processing_status}`,
                        ]
                      : []),
                  ].map((x, i) => (
                    <div key={`${x}${i}`}>
                      <span className="event-check">
                        <Check size={12} />
                      </span>
                      <span>{x}</span>
                      <small>{i === 0 ? "JUST NOW" : `STEP ${i + 1}`}</small>
                    </div>
                  ))}
                </div>
                <Link to={`/app/invoices/${live.id}`} className="text-link">
                  Open invoice details <ArrowRight size={14} />
                </Link>
              </div>
            )}
            {probeStatus !== null && (
              <div className="live-result">
                <div className="result-header">
                  <div>
                    <span className="eyebrow">WEBHOOK SIGNATURE PROBE</span>
                    <b>Expected rejection</b>
                  </div>
                  <span className="status-pill status-rejected">
                    <i />
                    {probeStatus}
                  </span>
                </div>
                <p>
                  Actual response from the local endpoint. The deliberately
                  invalid signature must fail before payload processing.
                </p>
                <a
                  className="text-link"
                  href="/docs"
                  target="_blank"
                  rel="noreferrer"
                >
                  Webhook API contract <ArrowRight size={14} />
                </a>
              </div>
            )}
            {!live && probeStatus === null && (
              <div className="empty-stage">
                <div className="empty-stage-icon">{selected.icon}</div>
                <b>Ready when you are</b>
                <span>
                  The request will use synthetic data and the selected API
                  scenario.
                </span>
              </div>
            )}
          </div>
          <div className="stage-footer">
            <span>
              <LockKeyholeIcon /> Key never leaves this browser session
            </span>
            <div>
              {scenario === "duplicate" && prior && (
                <button
                  className="button button-secondary"
                  onClick={() => run.mutate(true)}
                  disabled={run.isPending}
                >
                  Replay same request
                </button>
              )}
              <button
                className="button button-primary"
                onClick={() => {
                  setMessage("");
                  setProbeStatus(null);
                  run.mutate(scenario === "duplicate" && Boolean(prior));
                }}
                disabled={run.isPending || !selected.available}
              >
                {run.isPending ? (
                  <>
                    <LoaderCircle className="spin" /> Running…
                  </>
                ) : (
                  <>
                    <Play size={14} />
                    {scenario === "invalid-webhook"
                      ? "Send invalid signature"
                      : scenario === "duplicate" && prior
                        ? "Run again"
                        : "Run scenario"}
                  </>
                )}
              </button>
            </div>
          </div>
        </section>
      </div>
      <p className="playground-footnote">
        Unsupported scenarios are marked and disabled. See the{" "}
        <Link to="/app/recovery">Recovery Center</Link> to inspect authorized
        recovery controls.
      </p>
    </div>
  );
}
function LockKeyholeIcon() {
  return <ShieldCheck size={14} />;
}
