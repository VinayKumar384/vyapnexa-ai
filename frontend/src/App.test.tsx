import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "./App";

function renderApp() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function mockHealth(body: object, ok = true) {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({ ok, status: ok ? 200 : 500, json: () => Promise.resolve(body) }),
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("App", () => {
  it("shows the dashboard with honest empty KPI cards", () => {
    mockHealth({ status: "ok", version: "0.1.0", environment: "test", database: "connected" });
    renderApp();

    expect(screen.getByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.getByLabelText("Revenue: no data yet")).toBeInTheDocument();
  });

  it("reports a connected backend", async () => {
    mockHealth({ status: "ok", version: "0.1.0", environment: "test", database: "connected" });
    renderApp();

    expect(
      await screen.findByText("Backend and database connected · v0.1.0"),
    ).toBeInTheDocument();
  });

  it("reports when the database is unavailable", async () => {
    mockHealth({ status: "degraded", version: "0.1.0", environment: "test", database: "unavailable" });
    renderApp();

    expect(await screen.findByText("Backend up · database unavailable")).toBeInTheDocument();
  });

  it("navigates to the upload screen", async () => {
    mockHealth({ status: "ok", version: "0.1.0", environment: "test", database: "connected" });
    renderApp();

    const sidebar = screen.getByRole("navigation", { name: "Main" });
    await userEvent.click(within(sidebar).getByRole("link", { name: /upload data/i }));

    expect(screen.getByRole("heading", { name: "Upload data" })).toBeInTheDocument();
  });
});
