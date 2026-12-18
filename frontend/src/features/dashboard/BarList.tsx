import { formatRupees } from "../../lib/format";

type Row = { name: string; revenue: number; share_pct: number; detail: string };

/** Ranked horizontal bars: readable on a phone and accessible as a plain list. */
export function BarList({ title, rows }: { title: string; rows: Row[] }) {
  const top = Math.max(...rows.map((r) => r.revenue), 1);
  return (
    <section className="rounded-2xl border border-line bg-card p-4 md:p-6">
      <h2 className="text-base font-semibold">{title}</h2>
      <ol className="mt-4 space-y-3">
        {rows.map((row) => (
          <li key={row.name}>
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="min-w-0 break-words font-medium">{row.name}</span>
              <span className="shrink-0 tabular-nums">{formatRupees(row.revenue)}</span>
            </div>
            <div
              className="mt-1 h-2 overflow-hidden rounded-full bg-brand-soft"
              aria-hidden="true"
            >
              <div
                className="h-full rounded-full bg-brand"
                style={{ width: `${(100 * row.revenue) / top}%` }}
              />
            </div>
            <p className="mt-1 text-xs text-muted">
              {row.share_pct}% of revenue · {row.detail}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
