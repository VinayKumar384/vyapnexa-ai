import { formatNumber } from "../../lib/format";
import type { Run } from "../../services/api";
import { scoreTone } from "./score";

type Stage = { label: string; value: string; note: string; tone: string };

/** Shows how many rows went in, what was removed and why, and how many came out clean. */
export function PipelineView({ run }: { run: Run }) {
  const score = run.quality_score ?? 0;
  const tone = scoreTone(score);
  const total = Math.max(run.rows_in, 1);
  const pct = (n: number) => `${(100 * n) / total}%`;

  const stages: Stage[] = [
    { label: "Rows received", value: formatNumber(run.rows_in), note: "In your file", tone: "" },
    {
      label: "Duplicates removed",
      value: `−${formatNumber(run.duplicates_removed)}`,
      note: "First copy kept",
      tone: "text-warn",
    },
    {
      label: "Rejected",
      value: `−${formatNumber(run.rows_rejected)}`,
      note: "Broke a rule",
      tone: "text-bad",
    },
    {
      label: "Clean rows",
      value: formatNumber(run.rows_clean),
      note: "Used for analytics",
      tone: "text-good",
    },
  ];

  return (
    <section
      aria-label="Pipeline summary"
      className="rounded-2xl border border-line bg-card p-4 md:p-6"
    >
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-medium tracking-wide text-muted uppercase">Quality score</p>
          <p className={`mt-1 text-4xl font-semibold ${tone.text}`}>
            {score.toFixed(1)}
            <span className="text-base font-normal text-muted"> / 100</span>
          </p>
        </div>
        <p className={`text-sm font-medium ${tone.text}`}>{tone.label}</p>
      </div>

      <dl className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-4">
        {stages.map((stage) => (
          <div key={stage.label} className="rounded-xl bg-paper p-3">
            <dt className="text-xs text-muted">{stage.label}</dt>
            <dd className={`mt-1 text-2xl font-semibold ${stage.tone}`}>{stage.value}</dd>
            <p className="mt-0.5 text-xs text-muted">{stage.note}</p>
          </div>
        ))}
      </dl>

      <div
        className="mt-5 flex h-3 overflow-hidden rounded-full bg-paper"
        role="img"
        aria-label={`Of ${formatNumber(run.rows_in)} rows, ${formatNumber(run.rows_clean)} were clean, ${formatNumber(run.duplicates_removed)} duplicates and ${formatNumber(run.rows_rejected)} rejected`}
      >
        <span className="bg-good" style={{ width: pct(run.rows_clean) }} />
        <span className="bg-warn" style={{ width: pct(run.duplicates_removed) }} />
        <span className="bg-bad" style={{ width: pct(run.rows_rejected) }} />
      </div>
      <p className="mt-2 text-xs text-muted">
        Every row is accounted for: {formatNumber(run.rows_in)} in = {formatNumber(run.rows_clean)}{" "}
        clean + {formatNumber(run.duplicates_removed)} duplicates +{" "}
        {formatNumber(run.rows_rejected)} rejected.
      </p>
    </section>
  );
}
