import { vi } from "vitest";

import type { Run } from "../services/api";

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
