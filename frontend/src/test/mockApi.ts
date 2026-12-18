import { vi } from "vitest";

import type { Evidence, Overview, Run } from "../services/api";

type Reply = { status?: number; body: unknown };

/**
 * Replace fetch with a fake API. Keys look like "GET /runs/1" and match by prefix, longest
 * first, so "GET /runs/1/removed" is not swallowed by "GET /runs". Unknown calls fail loudly.
 */
export function mockApi(routes: Record<string, unknown | Reply>) {
  const keys = Object.keys(routes).sort((a, b) => b.length - a.length);
  const fetchMock = vi.fn((url: string, init?: RequestInit) => {
    const path = url.replace(/^.*\/api\/v1/, "");
    const call = `${init?.method ?? "GET"} ${path}`;
    const key = keys.find((candidate) => call.startsWith(candidate));
    if (!key) throw new Error(`Unmocked API call: ${call}`);

    const entry = routes[key];
    const isReply = typeof entry === "object" && entry !== null && "body" in entry;
    const reply = isReply ? (entry as Reply) : { body: entry };
    const status = reply.status ?? 200;
    return Promise.resolve({
      ok: status < 400,
      status,
      json: () => Promise.resolve(reply.body),
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

export const healthy = {
  status: "ok",
  version: "0.1.0",
  environment: "test",
  database: "connected",
};

export function makeRun(overrides: Partial<Run> = {}): Run {
  return {
    id: 1,
    dataset_id: 1,
    filename: "demo_shop_sales.csv",
    status: "succeeded",
    started_at: "2026-12-16T06:54:54Z",
    finished_at: "2026-12-16T06:54:55Z",
    rows_in: 3082,
    duplicates_removed: 60,
    rows_rejected: 44,
    rows_clean: 2978,
    quality_score: 96.6,
    reason_counts: { invalid_date: 15, duplicate: 60 },
    column_mapping: { order_id: "Invoice No" },
    error_message: null,
    ...overrides,
  };
}

export const emptyOverview: Overview = {
  has_data: false,
  range: null,
  kpis: [],
  trend: [],
  top_products: [],
  categories: [],
};

export const sampleOverview: Overview = {
  has_data: true,
  range: {
    available_start: "2025-03-01",
    available_end: "2025-03-31",
    start: "2025-03-01",
    end: "2025-03-31",
    previous_start: "2025-01-30",
    previous_end: "2025-02-28",
  },
  kpis: [
    { key: "revenue", label: "Revenue", value: 143111, previous: 130000, change_pct: 10.1 },
    { key: "orders", label: "Orders", value: 900, previous: 950, change_pct: -5.3 },
    { key: "aov", label: "Average order value", value: 159, previous: null, change_pct: null },
    { key: "units", label: "Units sold", value: 4200, previous: 4000, change_pct: 5 },
  ],
  trend: [
    { date: "2025-03-01", revenue: 4000, orders: 20 },
    { date: "2025-03-02", revenue: 5200, orders: 25 },
  ],
  top_products: [
    { product: "Basmati Rice 5kg", revenue: 30000, units: 60, orders: 50, share_pct: 21 },
    { product: "Toor Dal 1kg", revenue: 20000, units: 120, orders: 80, share_pct: 14 },
  ],
  categories: [{ category: "Grocery", revenue: 90000, units: 2000, share_pct: 62.9 }],
};

export const sampleEvidence: Evidence = {
  metric: "revenue",
  label: "Revenue",
  definition: "Sum of quantity x unit price for every validated sales line in the period.",
  formula: "SUM(line_total)",
  start: "2025-03-01",
  end: "2025-03-31",
  value: 143111,
  rows_used: 2978,
  recomputed_value: 143111,
  verified: true,
  sample_title: "Largest sales lines behind this number",
  sample: [
    {
      filename: "demo_shop_sales.csv",
      source_row: 12,
      order_id: "INV-1",
      order_date: "2025-03-01",
      product: "Basmati Rice 5kg",
      quantity: 2,
      unit_price: 450,
      line_total: 900,
    },
  ],
};
