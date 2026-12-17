import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { healthy, mockApi } from "./test/mockApi";
import { renderApp } from "./test/renderApp";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("App", () => {
  it("shows the dashboard with honest empty KPI cards", () => {
    mockApi({ "GET /health": healthy });
    renderApp();

    expect(screen.getByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.getByLabelText("Revenue: no data yet")).toBeInTheDocument();
  });

  it("reports a connected backend", async () => {
    mockApi({ "GET /health": healthy });
    renderApp();

    expect(await screen.findByTitle("Backend and database connected · v0.1.0")).toBeInTheDocument();
  });

  it("reports when the database is unavailable", async () => {
    mockApi({ "GET /health": { ...healthy, status: "degraded", database: "unavailable" } });
    renderApp();

    expect(await screen.findByTitle("Backend up · database unavailable")).toBeInTheDocument();
  });

  it("navigates to the upload screen", async () => {
    mockApi({ "GET /health": healthy, "GET /runs": [] });
    renderApp();

    const sidebar = screen.getByRole("navigation", { name: "Main" });
    await userEvent.click(within(sidebar).getByRole("link", { name: /upload data/i }));

    expect(screen.getByRole("heading", { name: "Upload data" })).toBeInTheDocument();
  });
});
