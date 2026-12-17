import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { healthy, makeRun, mockApi } from "../../test/mockApi";
import { renderApp } from "../../test/renderApp";
import { PipelineView } from "./PipelineView";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PipelineView", () => {
  it("shows every stage and states that all rows are accounted for", () => {
    render(<PipelineView run={makeRun()} />);

    expect(screen.getByText("96.6")).toBeInTheDocument();
    expect(screen.getByText("Excellent")).toBeInTheDocument();
    expect(screen.getByText("3,082")).toBeInTheDocument(); // Indian digit grouping
    expect(screen.getByText("−60")).toBeInTheDocument();
    expect(screen.getByText("−44")).toBeInTheDocument();
    expect(screen.getByText("2,978")).toBeInTheDocument();
    expect(
      screen.getByText(/3,082 in = 2,978 clean \+ 60 duplicates \+\s*44 rejected/),
    ).toBeInTheDocument();
  });

  it("flags a poor score", () => {
    render(<PipelineView run={makeRun({ quality_score: 61.2 })} />);

    expect(screen.getByText("Needs attention")).toBeInTheDocument();
  });
});

describe("Data quality page", () => {
  it("shows the report for a run, including the original values of removed rows", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /runs/1/removed": {
        total: 1,
        items: [
          {
            row_number: 50,
            reason: "invalid_date",
            raw_data: { "Invoice No": "INV-00022", Date: "31/02/2026", Qty: "6", Rate: "" },
          },
        ],
      },
      "GET /runs/1": makeRun(),
    });
    renderApp("/data-quality/1");

    expect(await screen.findByText("demo_shop_sales.csv")).toBeInTheDocument();
    expect(await screen.findByText(/Date: 31\/02\/2026/)).toBeInTheDocument();
    expect(screen.getByText(/Rate: \(empty\)/)).toBeInTheDocument();
    expect(screen.getAllByText("Invalid date").length).toBeGreaterThan(0);
    expect(screen.getByText("50")).toBeInTheDocument();
  });

  it("falls back to the latest run when no run is chosen", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /runs/7/removed": { total: 0, items: [] },
      "GET /runs": [makeRun({ id: 7, filename: "march.csv" })],
    });
    renderApp("/data-quality");

    expect(await screen.findByText("march.csv")).toBeInTheDocument();
  });

  it("explains what to do when nothing has been uploaded", async () => {
    mockApi({ "GET /health": healthy, "GET /runs": [] });
    renderApp("/data-quality");

    expect(await screen.findByText("Nothing to check yet")).toBeInTheDocument();
    const page = within(screen.getByRole("main"));
    expect(page.getByRole("link", { name: /upload data/i })).toHaveAttribute("href", "/upload");
  });

  it("shows the reason when a file could not be processed", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /runs/3": makeRun({
        id: 3,
        status: "failed",
        quality_score: null,
        error_message: "Missing required columns: unit_price (e.g. unit_price, price, rate).",
      }),
    });
    renderApp("/data-quality/3");

    expect(await screen.findByText("This file could not be processed")).toBeInTheDocument();
    expect(screen.getByText(/Missing required columns/)).toBeInTheDocument();
  });
});
