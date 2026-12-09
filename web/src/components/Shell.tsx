import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Check,
  ChevronDown,
  ChevronRight,
  Command,
  FileClock,
  FilePlus2,
  FileText,
  Fingerprint,
  Gauge,
  Github,
  KeyRound,
  Layers3,
  LifeBuoy,
  LockKeyhole,
  Menu,
  Moon,
  Network,
  PanelLeftClose,
  PanelLeftOpen,
  Play,
  Search,
  ShieldCheck,
  Sun,
  Webhook,
  X,
} from "lucide-react";
import { useSession } from "../session";

const publicNav = [
  { label: "Product", href: "/product", icon: Layers3 },
  { label: "Features", href: "/features", icon: Fingerprint },
  { label: "How it works", href: "/how-it-works", icon: Network },
  { label: "Playground", href: "/playground", icon: Play },
  { label: "Developers", href: "/developers", icon: BookOpen },
  { label: "Security", href: "/security", icon: LockKeyhole },
];
const sideGroups = [
  {
    title: "Workspace",
    items: [
      { label: "Overview", href: "/app", icon: Gauge },
      { label: "Invoices", href: "/app/invoices", icon: FileText },
      { label: "New invoice", href: "/app/invoices/new", icon: FilePlus2 },
    ],
  },
  {
    title: "Operations",
    items: [
      { label: "Processing jobs", href: "/app/jobs", icon: Activity },
      { label: "Webhooks", href: "/app/webhooks", icon: Webhook },
      { label: "Recovery center", href: "/app/recovery", icon: LifeBuoy },
      { label: "Audit log", href: "/app/audit", icon: FileClock },
      { label: "Metrics", href: "/app/metrics", icon: Gauge },
    ],
  },
];

function Brand({ inverse = false }: { inverse?: boolean }) {
  return (
    <Link
      to="/"
      className={`brand ${inverse ? "brand-inverse" : ""}`}
      aria-label="InvoiceGuard home"
    >
      <span className="brand-mark">
        <ShieldCheck size={21} strokeWidth={2.2} />
      </span>
      <span>
        invoice<span className="brand-strong">guard</span>
      </span>
    </Link>
  );
}

export function PublicLayout() {
  const [menu, setMenu] = useState(false);
  const { theme, toggleTheme } = useSession();
  useEffect(() => {
    if (!menu) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenu(false);
        document.getElementById("public-menu-button")?.focus();
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [menu]);
  return (
    <div className="public-shell">
      <header className="topbar public-topbar">
        <div className="nav-inner">
          <Brand />
          <nav
            className={`public-nav ${menu ? "nav-open" : ""}`}
            id="public-navigation"
            aria-label="Main navigation"
          >
            {publicNav.map((item) => (
              <NavLink
                onClick={() => setMenu(false)}
                key={item.href}
                to={item.href}
                className={({ isActive }) =>
                  isActive ? "nav-link active" : "nav-link"
                }
              >
                {item.label}
              </NavLink>
            ))}
            <a
              className="nav-link"
              href="/docs"
              target="_blank"
              rel="noreferrer"
            >
              API reference <ArrowRight size={13} />
            </a>
          </nav>
          <div className="nav-actions">
            <button
              className="icon-btn theme-btn"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
            >
              {theme === "light" ? <Moon size={17} /> : <Sun size={17} />}
            </button>
            <Link className="nav-signin" to="/app">
              Workspace <ArrowRight size={14} />
            </Link>
            <button
              className="menu-toggle icon-btn"
              id="public-menu-button"
              onClick={() => setMenu((x) => !x)}
              aria-expanded={menu}
              aria-controls="public-navigation"
              aria-label={menu ? "Close navigation" : "Open navigation"}
            >
              {menu ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
      <main>
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}

export function WorkspaceLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { theme, toggleTheme, clearKey, apiKey } = useSession();
  const location = useLocation();
  useEffect(() => {
    if (!mobileOpen) return;
    const opener = document.getElementById("workspace-menu-button");
    document
      .querySelector<HTMLAnchorElement>(".workspace-sidebar .sidebar-link")
      ?.focus();
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileOpen(false);
        opener?.focus();
        return;
      }
      if (event.key === "Tab") {
        const sidebar = document.getElementById("workspace-sidebar");
        const controls = sidebar?.querySelectorAll<HTMLElement>(
          "a[href], button:not([disabled]), input:not([disabled]), select:not([disabled])",
        );
        if (!controls?.length) return;
        const first = controls[0];
        const last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [mobileOpen]);
  const section =
    location.pathname === "/app/invoices/new"
      ? "New invoice"
      : location.pathname === "/app/settings"
        ? "API key & settings"
        : (sideGroups
            .flatMap((g) => g.items)
            .find(
              (x) =>
                location.pathname === x.href ||
                (x.href !== "/app" &&
                  location.pathname.startsWith(`${x.href}/`)),
            )?.label ?? "InvoiceGuard");
  return (
    <div
      className={`workspace-layout ${collapsed ? "sidebar-collapsed" : ""} ${mobileOpen ? "mobile-sidebar-open" : ""}`}
    >
      <aside
        id="workspace-sidebar"
        className="workspace-sidebar"
        aria-label="Workspace navigation"
        role={mobileOpen ? "dialog" : undefined}
        aria-modal={mobileOpen || undefined}
      >
        <div className="sidebar-brand-row">
          <Brand />
          <button
            className="icon-btn collapse-toggle"
            onClick={() => setCollapsed((x) => !x)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? (
              <PanelLeftOpen size={17} />
            ) : (
              <PanelLeftClose size={17} />
            )}
          </button>
        </div>
        <div className="workspace-select">
          <span className="workspace-avatar">T</span>
          <span className="workspace-name">
            <strong>Tenant workspace</strong>
            <small>Scoped by API key</small>
          </span>
          <LockKeyhole size={14} />
        </div>
        <Link className="quick-search" to="/app/invoices">
          <Search size={15} />
          <span>Browse invoices</span>
          <ArrowRight size={13} />
        </Link>
        <div className="sidebar-scroll">
          {sideGroups.map((group) => (
            <div className="sidebar-group" key={group.title}>
              <p className="sidebar-label">{group.title}</p>
              {group.items.map((item) => (
                <NavLink
                  end
                  key={item.href}
                  to={item.href}
                  title={collapsed ? item.label : undefined}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) => {
                    const invoiceDetailActive =
                      item.href === "/app/invoices" &&
                      location.pathname.startsWith("/app/invoices/") &&
                      location.pathname !== "/app/invoices/new";
                    return `sidebar-link ${isActive || invoiceDetailActive ? "selected" : ""}`;
                  }}
                >
                  <item.icon size={17} />
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </div>
          ))}
          <div className="sidebar-group">
            <p className="sidebar-label">Resources</p>
            <a className="sidebar-link" href="/docs">
              <BookOpen size={17} />
              <span>API documentation</span>
            </a>
            <Link className="sidebar-link" to="/playground">
              <Play size={17} />
              <span>Live playground</span>
            </Link>
          </div>
        </div>
        <div className="sidebar-bottom">
          <Link
            to="/app/settings"
            className={`sidebar-link ${location.pathname === "/app/settings" ? "selected" : ""}`}
          >
            <KeyRound size={17} />
            <span>API key & settings</span>
          </Link>
          <div className="sidebar-user">
            <span className="user-avatar">IG</span>
            <span>
              <strong>API key session</strong>
              <small>Browser memory only</small>
            </span>
            <button
              className="icon-btn"
              onClick={toggleTheme}
              aria-label="Toggle theme"
            >
              {theme === "light" ? <Moon size={16} /> : <Sun size={16} />}
            </button>
          </div>
        </div>
      </aside>
      {mobileOpen && (
        <button
          className="mobile-backdrop"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        />
      )}
      <div className="workspace-main">
        <header className="workspace-topbar">
          <button
            id="workspace-menu-button"
            className="icon-btn mobile-menu"
            onClick={() => setMobileOpen(true)}
            aria-expanded={mobileOpen}
            aria-controls="workspace-sidebar"
            aria-label="Open navigation"
          >
            <Menu size={19} />
          </button>
          <div className="breadcrumbs">
            <Link to="/">InvoiceGuard</Link>
            <ChevronRight size={14} />
            <span>{section}</span>
          </div>
          <div className="topbar-right">
            <span className="environment-chip">
              <i /> {apiKey ? "API key connected" : "Not connected"}
            </span>
            <a
              href="/docs"
              className="icon-btn"
              aria-label="API reference"
              title="API reference"
            >
              <BookOpen size={17} />
            </a>
            <button
              className="text-btn"
              onClick={() => {
                clearKey();
                if (location.pathname !== "/app/settings")
                  window.location.assign("/app/settings");
              }}
            >
              Disconnect
            </button>
          </div>
        </header>
        <div className="workspace-content">
          <Outlet />
        </div>
      </div>
    </div>
  );
}

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-top">
        <div>
          <Brand />
          <p>
            Reliable invoice processing, from first request to final
            reconciliation.
          </p>
          <span className="portfolio-note">
            An independent engineering portfolio project. No live provider or
            customer transactions.
          </span>
        </div>
        <div className="footer-links">
          <div>
            <strong>Explore</strong>
            <Link to="/product">Product</Link>
            <Link to="/features">Features</Link>
            <Link to="/how-it-works">How it works</Link>
            <Link to="/playground">Playground</Link>
          </div>
          <div>
            <strong>Developers</strong>
            <Link to="/developers">Quickstart</Link>
            <Link to="/integrations">Integration guide</Link>
            <Link to="/security">Security</Link>
            <Link to="/about">About</Link>
            <a href="/docs" target="_blank" rel="noreferrer">
              OpenAPI reference
            </a>
          </div>
          <div>
            <strong>Workspace</strong>
            <Link to="/app">Overview</Link>
            <Link to="/app/invoices">Invoices</Link>
            <Link to="/app/recovery">Recovery</Link>
          </div>
        </div>
      </div>
      <div className="footer-bottom">
        <span>
          © 2026 InvoiceGuard · Built as an independent portfolio project
        </span>
        <span>
          <ShieldCheck size={14} /> Local mock provider · No compliance claims
        </span>
      </div>
    </footer>
  );
}

export function WorkspaceGate({ children }: { children: React.ReactNode }) {
  const { apiKey } = useSession();
  const location = useLocation();
  if (!apiKey)
    return (
      <div className="gate-wrap">
        <div className="gate-card">
          <div className="gate-icon">
            <LockKeyhole />
          </div>
          <span className="eyebrow">Protected workspace</span>
          <h2>Connect your workspace</h2>
          <p>
            InvoiceGuard’s API is protected by scoped API keys. Connect a local
            key to view tenant data and use operational actions.
          </p>
          <Link
            className="button button-primary"
            to="/app/settings"
            state={{ from: location.pathname }}
          >
            Configure API key <ArrowRight size={16} />
          </Link>
          <div className="gate-note">
            <Fingerprint size={16} /> Your key stays in memory and is never
            saved in browser storage.
          </div>
        </div>
      </div>
    );
  return <>{children}</>;
}

export {
  Command,
  Github,
  Check,
  ChevronDown,
  ChevronRight,
  KeyRound,
  Search,
  ShieldCheck,
  X,
};
