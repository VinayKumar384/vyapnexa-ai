// In development, Vite proxies /api to the FastAPI server (see vite.config.ts).
// In production, set VITE_API_URL to the deployed backend, e.g. https://api.example.com
const API_BASE = import.meta.env.VITE_API_URL ?? "";

export type HealthResponse = {
  status: "ok" | "degraded";
  version: string;
  environment: string;
  database: "connected" | "unavailable";
};

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}/api/v1${path}`);
  if (!response.ok) {
    throw new Error(`Request to ${path} failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export const api = {
  health: () => getJson<HealthResponse>("/health"),
};
