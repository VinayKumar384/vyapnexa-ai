import { CheckCircle2, TriangleAlert, X } from "lucide-react";
import { useEffect, useRef } from "react";

import { useEvidence } from "../../hooks/useMetrics";
import { formatDay, formatNumber, formatRupees } from "../../lib/format";
import type { DateRange } from "../../services/api";

type Props = { metric: string; range: DateRange; onClose: () => void };

function show(metric: string, value: number | null): string {
  if (value === null) return "—";
  return metric === "revenue" || metric === "aov" ? formatRupees(value, true) : formatNumber(value);
}

/** "Show your work": definition, formula, row count, an independent re-check, and sample rows. */
export function EvidencePanel({ metric, range, onClose }: Props) {
  const { data, isPending, error } = useEvidence(metric, range);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-ink/40 md:items-center md:p-6">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="evidence-title"
        className="max-h-[90dvh] w-full overflow-y-auto rounded-t-2xl bg-card p-5 md:max-w-3xl md:rounded-2xl"
      >
        <div className="flex items-start justify-between gap-3">
          <h2 id="evidence-title" className="text-lg font-semibold">
            Show your work{data ? `: ${data.label}` : ""}
          </h2>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="rounded-lg p-1.5 text-muted hover:bg-brand-soft"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        {isPending && <p className="mt-4 text-sm text-muted">Calculating…</p>}
        {error && (
          <p role="alert" className="mt-4 text-sm text-bad">
            {error.message}
          </p>
        )}

        {data && (
          <div className="mt-4 space-y-5 text-sm">
            <p className="text-3xl font-semibold tabular-nums">{show(metric, data.value)}</p>
            <dl className="grid gap-3 sm:grid-cols-2">
              <div>
                <dt className="text-xs text-muted">What it means</dt>
                <dd className="mt-0.5">{data.definition}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Formula</dt>
                <dd className="mt-0.5 font-mono text-xs break-words">{data.formula}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Period</dt>
                <dd className="mt-0.5">
                  {formatDay(data.start)} to {formatDay(data.end)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Sales lines used</dt>
                <dd className="mt-0.5">{formatNumber(data.rows_used)} validated rows</dd>
              </div>
            </dl>

            <p
              className={`flex items-start gap-2 rounded-lg px-3 py-2 ${
                data.verified ? "bg-brand-soft text-good" : "bg-red-50 text-bad"
              }`}
            >
              {data.verified ? (
                <CheckCircle2 size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
              ) : (
                <TriangleAlert size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
              )}
              <span>
                {data.verified
                  ? `Double-checked: adding up the raw rows again gives ${show(metric, data.recomputed_value)}, the same number.`
                  : `Mismatch: the raw rows add up to ${show(metric, data.recomputed_value)}. Please report this.`}
              </span>
            </p>

            <div>
              <h3 className="text-xs font-medium text-muted">{data.sample_title}</h3>
              <div className="mt-2 overflow-x-auto rounded-lg border border-line">
                <table className="w-full min-w-[34rem] text-left text-xs">
                  <thead className="bg-paper text-muted">
                    <tr>
                      <th className="px-3 py-2 font-medium">Source</th>
                      <th className="px-3 py-2 font-medium">Product</th>
                      <th className="px-3 py-2 text-right font-medium">Qty × Price</th>
                      <th className="px-3 py-2 text-right font-medium">Line total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.sample.map((line) => (
                      <tr key={`${line.filename}-${line.source_row}`} className="border-t border-line">
                        <td className="px-3 py-2">
                          {line.filename}, row {line.source_row}
                        </td>
                        <td className="px-3 py-2 break-words">{line.product}</td>
                        <td className="px-3 py-2 text-right tabular-nums">
                          {line.quantity} × {formatRupees(line.unit_price, true)}
                        </td>
                        <td className="px-3 py-2 text-right tabular-nums">
                          {formatRupees(line.line_total, true)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
