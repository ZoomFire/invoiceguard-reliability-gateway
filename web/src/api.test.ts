import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, request, syntheticInvoice } from "./api";

afterEach(() => vi.unstubAllGlobals());

describe("frontend API client", () => {
  it("attaches the API key and performs one invoice-list request", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ items: [], page: 1, page_size: 20, total: 0 }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const response = await api.invoices("ig_test_key");

    expect(response.items).toEqual([]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/invoices?page=1&page_size=20");
    expect(new Headers(init.headers).get("X-API-Key")).toBe("ig_test_key");
  });

  it("converts standardized authorization errors into ApiError without retrying", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({ error: { code: "unauthorized", message: "Valid API credentials are required." } }),
        { status: 401, headers: { "Content-Type": "application/json" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(request("/invoices", "bad-key")).rejects.toMatchObject({
      name: "ApiError",
      status: 401,
      message: "Valid API credentials are required.",
    } satisfies Partial<ApiError>);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("generates synthetic invoice totals using exact integer cents", () => {
    const invoice = syntheticInvoice();
    const cents = (value: string) => BigInt(value.replace(".", ""));

    expect(invoice.currency).toBe("USD");
    expect(invoice.line_items[0].quantity).toBe("1.000");
    expect(cents(invoice.line_items[0].unit_price) + cents(invoice.line_items[0].tax_amount)).toBe(
      cents(invoice.total_amount),
    );
  });
});
