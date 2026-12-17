import { formatNumber } from "../../lib/format";
import type { Run } from "../../services/api";
import { reasonHint, reasonLabel } from "./reasons";

/** Why rows were removed, most common first, with a bar sized against the largest. */
export function ReasonBreakdown({ run }: { run: Run }) {
  const entries = Object.entries(run.reason_counts).sort((a, b) => b[1] - a[1]);
  if (entries.length === 0) {
    return (
      <section className="rounded-2xl border border-line bg-card p-4 md:p-6">
        <h2 className="text-base font-semibold">What was removed</h2>
        <p className="mt-2 text-sm text-muted">Nothing. Every row passed validation.</p>
      </section>
    );
  }
  const largest = entries[0][1];

  return (
    <section className="rounded-2xl border border-line bg-card p-4 md:p-6">
      <h2 className="text-base font-semibold">What was removed, and why</h2>
      <ul className="mt-4 space-y-3">
        {entries.map(([code, count]) => (
          <li key={code}>
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="font-medium">{reasonLabel(code)}</span>
              <span className="tabular-nums">{formatNumber(count)}</span>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-paper" aria-hidden="true">
              <div
                className={`h-full rounded-full ${code === "duplicate" ? "bg-warn" : "bg-bad"}`}
                style={{ width: `${(100 * count) / largest}%` }}
              />
            </div>
            <p className="mt-1 text-xs text-muted">{reasonHint(code)}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
