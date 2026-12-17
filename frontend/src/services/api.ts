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

export const api = {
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
