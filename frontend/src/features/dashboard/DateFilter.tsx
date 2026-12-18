import { formatDay, shiftDay } from "../../lib/format";
import type { DateRange, Overview } from "../../services/api";

type Props = {
  range: NonNullable<Overview["range"]>;
  value: DateRange;
  onChange: (range: DateRange) => void;
};

/** Presets count back from the latest date in the data, so they work on any file. */
export function DateFilter({ range, value, onChange }: Props) {
  const { available_start: first, available_end: last } = range;
  const presets = [
    { label: "All time", range: {} },
    { label: "Last 30 days", range: { start: shiftDay(last, -29), end: last } },
    { label: "Last 7 days", range: { start: shiftDay(last, -6), end: last } },
  ];
  const isActive = (r: DateRange) =>
    (r.start ?? first) === range.start && (r.end ?? last) === range.end;

  const inputClass =
    "rounded-lg border border-line bg-card px-2 py-1.5 text-sm focus:outline-2 focus:outline-brand";

  return (
    <div className="mb-4 flex flex-wrap items-end gap-x-4 gap-y-3">
      <div role="group" aria-label="Quick ranges" className="flex gap-1.5">
        {presets.map((preset) => (
          <button
            key={preset.label}
            type="button"
            aria-pressed={isActive(preset.range)}
            onClick={() => onChange(preset.range)}
            className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
              isActive(preset.range)
                ? "border-brand bg-brand text-white"
                : "border-line bg-card text-ink hover:bg-brand-soft"
            }`}
          >
            {preset.label}
          </button>
        ))}
      </div>
      <label className="text-xs text-muted">
        From
        <input
          type="date"
          className={`${inputClass} mt-1 block`}
          min={first}
          max={last}
          value={range.start}
          onChange={(e) => e.target.value && onChange({ ...value, start: e.target.value })}
        />
      </label>
      <label className="text-xs text-muted">
        To
        <input
          type="date"
          className={`${inputClass} mt-1 block`}
          min={first}
          max={last}
          value={range.end}
          onChange={(e) => e.target.value && onChange({ ...value, end: e.target.value })}
        />
      </label>
      <p className="pb-2 text-xs text-muted">
        Showing {formatDay(range.start)} to {formatDay(range.end)}
      </p>
    </div>
  );
}
