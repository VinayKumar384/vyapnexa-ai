// In development, Vite proxies /api to the FastAPI server (see vite.config.ts).
// In production, set VITE_API_URL to the deployed backend, e.g. https://api.example.com
const API_BASE = import.meta.env.VITE_API_URL ?? "";

export type HealthResponse = {
  status: "ok" | "degraded";
  version: string;
  environment: string;
  database: "connected" | "unavailable";
};

export type Run = {
  id: number;
  dataset_id: number;
  filename: string;
  status: "running" | "succeeded" | "failed";
  started_at: string;
  finished_at: string | null;
  rows_in: number;
  duplicates_removed: number;
  rows_rejected: number;
  rows_clean: number;
  quality_score: number | null;
  reason_counts: Record<string, number>;
  column_mapping: Record<string, string>;
  error_message: string | null;
};

export type RemovedRow = {
  row_number: number;
  reason: string;
  raw_data: Record<string, string>;
};

export type RemovedPage = {
  total: number;
  items: RemovedRow[];
};

export type Kpi = {
  key: "revenue" | "orders" | "aov" | "units";
  label: string;
  value: number | null;
  previous: number | null;
  change_pct: number | null;
};

export type Overview = {
  has_data: boolean;
  range: {
    available_start: string;
    available_end: string;
    start: string;
    end: string;
    previous_start: string;
    previous_end: string;
  } | null;
  kpis: Kpi[];
  trend: { date: string; revenue: number; orders: number }[];
  top_products: { product: string; revenue: number; units: number; orders: number; share_pct: number }[];
  categories: { category: string; revenue: number; units: number; share_pct: number }[];
};

export type Evidence = {
  metric: string;
  label: string;
  definition: string;
  formula: string;
  start: string;
  end: string;
  value: number | null;
  rows_used: number;
  recomputed_value: number | null;
  verified: boolean;
  sample_title: string;
  sample: {
    filename: string;
    source_row: number;
    order_id: string;
    order_date: string;
    product: string;
    quantity: number;
    unit_price: number;
    line_total: number;
  }[];
};

export type AssistantStep = {
  tool: string;
  args: Record<string, unknown>;
  result: Record<string, unknown>;
};

export type AssistantAnswer = {
  answer: string;
  verified: boolean;
  unverified_numbers: string[];
  used_data: boolean;
  live_model: boolean;
  provider: string;
  steps: AssistantStep[];
};

export type DateRange = { start?: string; end?: string };

/** An error from the API, with a message that is safe to show to the user. */
export class ApiError extends Error {
  status: number;
  /** Set when the same file was uploaded before: the run that holds its results. */
  existingRunId: number | null;

  constructor(message: string, status: number, existingRunId: number | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.existingRunId = existingRunId;
  }
}

async function toApiError(response: Response): Promise<ApiError> {
  let message = `Something went wrong (status ${response.status}).`;
  let existingRunId: number | null = null;
  try {
    const detail: unknown = ((await response.json()) as { detail?: unknown }).detail;
    if (typeof detail === "string") {
      message = detail;
    } else if (detail && typeof detail === "object" && "message" in detail) {
      const known = detail as { message: string; run_id?: number | null };
      message = known.message;
      existingRunId = known.run_id ?? null;
    }
  } catch {
    // The body was not JSON; keep the generic message.
  }
  return new ApiError(message, response.status, existingRunId);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}/api/v1${path}`, init);
  if (!response.ok) {
    throw await toApiError(response);
  }
  return (await response.json()) as T;
}

function rangeParams(range: DateRange, extra: Record<string, string> = {}): string {
  const params = new URLSearchParams(extra);
  if (range.start) params.set("start", range.start);
  if (range.end) params.set("end", range.end);
  const text = params.toString();
  return text ? `?${text}` : "";
}

export const api = {
  ask: (question: string) =>
    request<AssistantAnswer>("/assistant/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    }),
  overview: (range: DateRange) => request<Overview>(`/metrics/overview${rangeParams(range)}`),
  evidence: (metric: string, range: DateRange) =>
    request<Evidence>(`/metrics/evidence${rangeParams(range, { metric })}`),
  health: () => request<HealthResponse>("/health"),
  listRuns: () => request<Run[]>("/runs"),
  getRun: (id: number) => request<Run>(`/runs/${id}`),
  listRemoved: (runId: number, options: { reason?: string; limit: number; offset: number }) => {
    const params = new URLSearchParams({
      limit: String(options.limit),
      offset: String(options.offset),
    });
    if (options.reason) params.set("reason", options.reason);
    return request<RemovedPage>(`/runs/${runId}/removed?${params}`);
  },
  uploadFile: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Run>("/datasets/upload", { method: "POST", body: form });
  },
  loadDemo: () => request<Run>("/datasets/demo", { method: "POST" }),
};
