import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { PublicLayout, WorkspaceGate } from "./Shell";
import { SessionProvider } from "../session";

afterEach(() => {
  cleanup();
  document.documentElement.dataset.theme = "light";
});

function renderPublicSite() {
  return render(
    <SessionProvider>
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route index element={<h1>Home test page</h1>} />
            <Route path="product" element={<h1>Product test page</h1>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </SessionProvider>,
  );
}

describe("public navigation and workspace gate", () => {
  it("navigates to a public page and closes the mobile menu", async () => {
    const user = userEvent.setup();
    renderPublicSite();

    await user.click(screen.getByRole("button", { name: "Open navigation" }));
    const navigation = screen.getByRole("navigation", { name: "Main navigation" });
    await user.click(within(navigation).getByRole("link", { name: "Product" }));

    expect(await screen.findByRole("heading", { name: "Product test page" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Open navigation" }).getAttribute("aria-expanded")).toBe("false");
  });

  it("closes the expanded mobile menu with Escape", async () => {
    const user = userEvent.setup();
    renderPublicSite();

    const open = screen.getByRole("button", { name: "Open navigation" });
    await user.click(open);
    expect(screen.getByRole("button", { name: "Close navigation" }).getAttribute("aria-expanded")).toBe("true");
    await user.keyboard("{Escape}");
    expect(screen.getByRole("button", { name: "Open navigation" }).getAttribute("aria-expanded")).toBe("false");
  });

  it("toggles theme tokens and accessible control names", async () => {
    const user = userEvent.setup();
    renderPublicSite();

    await user.click(screen.getByRole("button", { name: "Switch to dark theme" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    await user.click(screen.getByRole("button", { name: "Switch to light theme" }));
    expect(document.documentElement.dataset.theme).toBe("light");
  });

  it("does not reveal workspace content before an API key is connected", () => {
    render(
      <SessionProvider>
        <MemoryRouter initialEntries={["/app/invoices"]}>
          <Routes>
            <Route
              path="/app/invoices"
              element={<WorkspaceGate><p>Protected invoice data</p></WorkspaceGate>}
            />
          </Routes>
        </MemoryRouter>
      </SessionProvider>,
    );

    expect(screen.getByRole("heading", { name: "Connect your workspace" })).toBeTruthy();
    expect(screen.queryByText("Protected invoice data")).toBeNull();
  });
});
