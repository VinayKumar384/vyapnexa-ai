import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { healthy, mockApi, sampleEvidence, sampleOverview } from "../../test/mockApi";
import { renderApp } from "../../test/renderApp";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("Dashboard with data", () => {
  it("shows KPIs, comparison, top products and categories", async () => {
    mockApi({ "GET /health": healthy, "GET /metrics/overview": sampleOverview });
    renderApp();

    expect(await screen.findByText("₹1,43,111")).toBeInTheDocument();
    expect(screen.getByText(/10\.1% up vs previous period/)).toBeInTheDocument();
    expect(screen.getByText(/5\.3% down vs previous period/)).toBeInTheDocument();
    expect(screen.getByText("No earlier period to compare")).toBeInTheDocument();
    expect(screen.getByText("Basmati Rice 5kg")).toBeInTheDocument();
    expect(screen.getByText("Grocery")).toBeInTheDocument();
  });

  it("applies a quick date range by asking the API again", async () => {
    const fetchMock = mockApi({ "GET /health": healthy, "GET /metrics/overview": sampleOverview });
    renderApp();
    await screen.findByText("₹1,43,111");

    await userEvent.click(screen.getByRole("button", { name: "Last 7 days" }));

    const urls = fetchMock.mock.calls.map((call) => String(call[0]));
    expect(urls.some((url) => url.includes("start=2025-03-25") && url.includes("end=2025-03-31"))).toBe(
      true,
    );
  });

  it("opens Show your work with the formula and the double-check", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /metrics/overview": sampleOverview,
      "GET /metrics/evidence": sampleEvidence,
    });
    renderApp();
    await screen.findByText("₹1,43,111");

    await userEvent.click(screen.getByRole("button", { name: "Show your work for Revenue" }));

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText("SUM(line_total)")).toBeInTheDocument();
    expect(within(dialog).getByText(/Double-checked/)).toBeInTheDocument();
    expect(within(dialog).getByText(/demo_shop_sales.csv, row 12/)).toBeInTheDocument();

    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("warns loudly when the double-check does not match", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /metrics/overview": sampleOverview,
      "GET /metrics/evidence": { ...sampleEvidence, verified: false, recomputed_value: 1 },
    });
    renderApp();
    await userEvent.click(await screen.findByRole("button", { name: "Show your work for Revenue" }));

    expect(await screen.findByText(/Mismatch/)).toBeInTheDocument();
  });

  it("shows an error message when the numbers cannot be loaded", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /metrics/overview": { status: 500, body: { detail: "Database unavailable." } },
    });
    renderApp();

    expect(await screen.findByRole("alert")).toHaveTextContent("Database unavailable.");
  });
});
