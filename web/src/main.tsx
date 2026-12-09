import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { SessionProvider } from "./session";
import {
  PublicLayout,
  WorkspaceGate,
  WorkspaceLayout,
} from "./components/Shell";
import {
  AboutPage,
  DevelopersPage,
  FeaturesPage,
  HowItWorksPage,
  HomePage,
  IntegrationGuidePage,
  ProductPage,
  SecurityPage,
} from "./pages/PublicPages";
import { PlaygroundPage } from "./pages/PlaygroundPage";
import {
  AuditPage,
  InvoiceCreatePage,
  InvoiceDetailPage,
  InvoiceListPage,
  JobDetailPage,
  JobsPage,
  MetricsPage,
  OverviewPage,
  RecoveryPage,
  SettingsPage,
  WebhooksPage,
} from "./pages/WorkspacePages";
import "./styles.css";
import "./workspace.css";
import "./workspace-details.css";

const client = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 5000, refetchOnWindowFocus: false, retry: false },
    mutations: { retry: false },
  },
});
function Protected({ children }: { children: React.ReactNode }) {
  return <WorkspaceGate>{children}</WorkspaceGate>;
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={client}>
      <SessionProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<PublicLayout />}>
              <Route index element={<HomePage />} />
              <Route path="product" element={<ProductPage />} />
              <Route path="features" element={<FeaturesPage />} />
              <Route path="how-it-works" element={<HowItWorksPage />} />
              <Route path="playground" element={<PlaygroundPage />} />
              <Route path="developers" element={<DevelopersPage />} />
              <Route path="integrations" element={<IntegrationGuidePage />} />
              <Route path="security" element={<SecurityPage />} />
              <Route path="about" element={<AboutPage />} />
            </Route>
            <Route path="app" element={<WorkspaceLayout />}>
              <Route
                index
                element={
                  <Protected>
                    <OverviewPage />
                  </Protected>
                }
              />
              <Route path="settings" element={<SettingsPage />} />
              <Route
                path="invoices"
                element={
                  <Protected>
                    <InvoiceListPage />
                  </Protected>
                }
              />
              <Route
                path="invoices/new"
                element={
                  <Protected>
                    <InvoiceCreatePage />
                  </Protected>
                }
              />
              <Route
                path="invoices/:id"
                element={
                  <Protected>
                    <InvoiceDetailPage />
                  </Protected>
                }
              />
              <Route
                path="jobs"
                element={
                  <Protected>
                    <JobsPage />
                  </Protected>
                }
              />
              <Route
                path="jobs/:id"
                element={
                  <Protected>
                    <JobDetailPage />
                  </Protected>
                }
              />
              <Route
                path="webhooks"
                element={
                  <Protected>
                    <WebhooksPage />
                  </Protected>
                }
              />
              <Route
                path="recovery"
                element={
                  <Protected>
                    <RecoveryPage />
                  </Protected>
                }
              />
              <Route
                path="audit"
                element={
                  <Protected>
                    <AuditPage />
                  </Protected>
                }
              />
              <Route
                path="metrics"
                element={
                  <Protected>
                    <MetricsPage />
                  </Protected>
                }
              />
              <Route path="*" element={<Navigate to="/app" replace />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </SessionProvider>
    </QueryClientProvider>
  </React.StrictMode>,
);
