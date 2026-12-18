import { IndianRupee, ReceiptText, TrendingUp, Package, Upload } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { PageHeader } from "../../components/common/PageHeader";
import { useOverview } from "../../hooks/useMetrics";
import { formatNumber } from "../../lib/format";
import type { DateRange } from "../../services/api";
import { BarList } from "./BarList";
import { DateFilter } from "./DateFilter";
import { EvidencePanel } from "./EvidencePanel";
import { KpiTile } from "./KpiTile";
import { TrendChart } from "./TrendChart";

const emptyTiles = [
  { label: "Revenue", icon: IndianRupee },
  { label: "Orders", icon: ReceiptText },
  { label: "Average order value", icon: TrendingUp },
  { label: "Units sold", icon: Package },
];

export function DashboardPage() {
  const [range, setRange] = useState<DateRange>({});
  const [evidenceMetric, setEvidenceMetric] = useState<string | null>(null);
  const { data, isPending, error } = useOverview(range);

  const header = (
    <PageHeader
      title="Dashboard"
      description="Your key numbers, calculated from validated data only."
    />
  );

  if (error) {
    return (
      <>
        {header}
        <p role="alert" className="rounded-xl border border-line bg-card p-4 text-sm text-bad">
          Could not load your numbers: {error.message}
        </p>
      </>
    );
  }

  if (isPending || !data?.has_data || !data.range) {
    return (
      <>
        {header}
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {emptyTiles.map(({ label, icon: Icon }) => (
            <article key={label} className="rounded-2xl border border-line bg-card p-4">
              <div className="flex items-center justify-between text-muted">
                <p className="text-xs">{label}</p>
                <Icon size={16} aria-hidden="true" />
              </div>
              <p className="mt-3 text-2xl font-semibold" aria-label={`${label}: no data yet`}>
                —
              </p>
              <p className="mt-1 text-xs text-muted">{isPending ? "Loading…" : "No data yet"}</p>
            </article>
          ))}
        </div>
        {!isPending && (
          <section className="mt-4 grid place-items-center rounded-2xl border border-line bg-card px-6 py-14 text-center">
            <div className="max-w-sm">
              <h2 className="text-lg font-semibold">Upload your first sales file</h2>
              <p className="mt-2 text-sm text-muted">
                Once a CSV or Excel file passes validation, sales trends and KPIs appear here,
                each traceable to its source rows.
              </p>
              <Link
                to="/upload"
                className="mt-5 inline-flex items-center gap-2 rounded-lg bg-brand px-4 py-2 text-sm font-medium text-white hover:opacity-90"
              >
                <Upload size={16} aria-hidden="true" />
                Go to upload
              </Link>
            </div>
          </section>
        )}
      </>
    );
  }

  return (
    <>
      {header}
      <DateFilter range={data.range} value={range} onChange={setRange} />

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {data.kpis.map((kpi) => (
          <KpiTile key={kpi.key} kpi={kpi} onShowWork={setEvidenceMetric} />
        ))}
      </div>

      <div className="mt-4">
        <TrendChart points={data.trend} />
      </div>

      <div className="mt-4 grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-2">
        <BarList
          title="Top products"
          rows={data.top_products.map((p) => ({
            name: p.product,
            revenue: p.revenue,
            share_pct: p.share_pct,
            detail: `${formatNumber(p.units)} units`,
          }))}
        />
        <BarList
          title="Sales by category"
          rows={data.categories.map((c) => ({
            name: c.category,
            revenue: c.revenue,
            share_pct: c.share_pct,
            detail: `${formatNumber(c.units)} units`,
          }))}
        />
      </div>

      {evidenceMetric && (
        <EvidencePanel
          metric={evidenceMetric}
          range={range}
          onClose={() => setEvidenceMetric(null)}
        />
      )}
    </>
  );
}
