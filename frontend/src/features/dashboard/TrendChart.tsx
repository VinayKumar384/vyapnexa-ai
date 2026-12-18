import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { formatDay, formatRupees, formatRupeesShort } from "../../lib/format";
import type { Overview } from "../../services/api";

export function TrendChart({ points }: { points: Overview["trend"] }) {
  const summary = `Daily revenue over ${points.length} days with sales`;
  return (
    <section className="rounded-2xl border border-line bg-card p-4 md:p-6">
      <h2 className="text-base font-semibold">Revenue by day</h2>
      <p className="mt-0.5 text-xs text-muted">Days with no sales are not shown.</p>
      <div className="mt-4 h-64" role="img" aria-label={summary}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={points} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
            <defs>
              <linearGradient id="revFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#0f3d3e" stopOpacity={0.25} />
                <stop offset="100%" stopColor="#0f3d3e" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#e3e1da" vertical={false} />
            <XAxis
              dataKey="date"
              tickFormatter={(d: string) => formatDay(d).replace(/ \d{4}$/, "")}
              tick={{ fontSize: 11, fill: "#5d6b69" }}
              minTickGap={32}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tickFormatter={formatRupeesShort}
              tick={{ fontSize: 11, fill: "#5d6b69" }}
              width={48}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              formatter={(value) => [formatRupees(Number(value), true), "Revenue"]}
              labelFormatter={(label) => formatDay(String(label))}
            />
            <Area
              type="monotone"
              dataKey="revenue"
              stroke="#0f3d3e"
              strokeWidth={2}
              fill="url(#revFill)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
