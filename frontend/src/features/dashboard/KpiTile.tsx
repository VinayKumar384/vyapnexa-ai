import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";

import { formatNumber, formatRupees } from "../../lib/format";
import type { Kpi } from "../../services/api";

function formatValue(kpi: Kpi): string {
  if (kpi.value === null) return "—";
  return kpi.key === "revenue" || kpi.key === "aov"
    ? formatRupees(kpi.value)
    : formatNumber(kpi.value);
}

function Change({ pct }: { pct: number | null }) {
  if (pct === null) return <span className="text-muted">No earlier period to compare</span>;
  if (pct === 0) {
    return (
      <span className="inline-flex items-center gap-1 text-muted">
        <Minus size={12} aria-hidden="true" /> Same as before
      </span>
    );
  }
  const up = pct > 0;
  const Icon = up ? ArrowUpRight : ArrowDownRight;
  return (
    <span className={`inline-flex items-center gap-1 ${up ? "text-good" : "text-bad"}`}>
      <Icon size={12} aria-hidden="true" />
      {Math.abs(pct)}% {up ? "up" : "down"} vs previous period
    </span>
  );
}

export function KpiTile({ kpi, onShowWork }: { kpi: Kpi; onShowWork: (key: string) => void }) {
  return (
    <article className="flex flex-col rounded-2xl border border-line bg-card p-4">
      <p className="text-xs text-muted">{kpi.label}</p>
      <p className="mt-2 text-2xl font-semibold tabular-nums">{formatValue(kpi)}</p>
      <p className="mt-1 text-xs">
        <Change pct={kpi.change_pct} />
      </p>
      <button
        type="button"
        onClick={() => onShowWork(kpi.key)}
        aria-label={`Show your work for ${kpi.label}`}
        className="mt-3 w-fit rounded text-xs font-medium text-brand underline underline-offset-2 hover:opacity-80"
      >
        Show your work
      </button>
    </article>
  );
}
