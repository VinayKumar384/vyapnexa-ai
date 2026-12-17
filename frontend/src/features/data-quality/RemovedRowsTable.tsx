import { ChevronLeft, ChevronRight } from "lucide-react";
import { useState } from "react";

import { useRemovedRows } from "../../hooks/useDatasets";
import { formatNumber } from "../../lib/format";
import type { Run } from "../../services/api";
import { reasonLabel } from "./reasons";

const PAGE_SIZE = 25;

/** The exact rows that were taken out, with their original values, so nothing is a black box. */
export function RemovedRowsTable({ run }: { run: Run }) {
  const [reason, setReason] = useState("");
  const [page, setPage] = useState(0);
  const { data, isPending, isError } = useRemovedRows(run.id, reason, page, PAGE_SIZE);

  const codes = Object.keys(run.reason_counts);
  const total = data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  if (codes.length === 0) return null;

  return (
    <section className="rounded-2xl border border-line bg-card p-4 md:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-semibold">Removed rows</h2>
        <label className="flex items-center gap-2 text-sm text-muted">
          Show
          <select
            value={reason}
            onChange={(event) => {
              setReason(event.target.value);
              setPage(0);
            }}
            className="rounded-lg border border-line bg-card px-2 py-1 text-ink"
          >
            <option value="">All reasons</option>
            {codes.map((code) => (
              <option key={code} value={code}>
                {reasonLabel(code)} ({formatNumber(run.reason_counts[code])})
              </option>
            ))}
          </select>
        </label>
      </div>

      {isError && <p className="mt-4 text-sm text-bad">Could not load the removed rows.</p>}
      {isPending && <p className="mt-4 text-sm text-muted">Loading…</p>}

      {data && (
        <>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[22rem] text-left text-sm">
              <thead className="text-xs text-muted">
                <tr className="border-b border-line">
                  <th className="py-2 pr-3 font-medium">Row in file</th>
                  <th className="py-2 pr-3 font-medium">Why</th>
                  <th className="py-2 font-medium">Original values</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => (
                  <tr key={`${item.row_number}-${item.reason}`} className="border-b border-line/60 align-top">
                    <td className="py-2 pr-3 tabular-nums">{item.row_number}</td>
                    <td className="py-2 pr-3">{reasonLabel(item.reason)}</td>
                    <td className="py-2 text-xs break-words text-muted">
                      {Object.entries(item.raw_data)
                        .map(([key, value]) => `${key}: ${value === "" ? "(empty)" : value}`)
                        .join(" · ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-3 flex items-center justify-between text-sm text-muted">
            <span>
              {formatNumber(total)} {total === 1 ? "row" : "rows"} · page {page + 1} of {pages}
            </span>
            <div className="flex gap-1">
              <button
                type="button"
                aria-label="Previous page"
                disabled={page === 0}
                onClick={() => setPage((p) => p - 1)}
                className="rounded-lg border border-line p-1.5 enabled:hover:bg-paper disabled:opacity-40"
              >
                <ChevronLeft size={16} aria-hidden="true" />
              </button>
              <button
                type="button"
                aria-label="Next page"
                disabled={page + 1 >= pages}
                onClick={() => setPage((p) => p + 1)}
                className="rounded-lg border border-line p-1.5 enabled:hover:bg-paper disabled:opacity-40"
              >
                <ChevronRight size={16} aria-hidden="true" />
              </button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
