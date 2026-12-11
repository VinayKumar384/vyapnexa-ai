import { useHealth } from "../../hooks/useHealth";

type Tone = "good" | "warn" | "idle";

const toneClasses: Record<Tone, string> = {
  good: "bg-good",
  warn: "bg-warn",
  idle: "bg-muted animate-pulse",
};

export function HealthBadge() {
  const { data, isError } = useHealth();

  let tone: Tone = "idle";
  let label = "Checking backend…";
  let shortLabel = "Checking…";

  if (isError) {
    tone = "warn";
    label = "Backend offline";
    shortLabel = "Offline";
  } else if (data?.database === "connected") {
    tone = "good";
    label = `Backend and database connected · v${data.version}`;
    shortLabel = "Connected";
  } else if (data) {
    tone = "warn";
    label = "Backend up · database unavailable";
    shortLabel = "Database down";
  }

  return (
    <div
      role="status"
      aria-live="polite"
      title={label}
      className="inline-flex items-center gap-2 rounded-full border border-line bg-card px-3 py-1 text-xs text-muted"
    >
      <span className={`h-2 w-2 rounded-full ${toneClasses[tone]}`} aria-hidden="true" />
      <span className="sm:hidden">{shortLabel}</span>
      <span className="hidden sm:inline">{label}</span>
    </div>
  );
}
