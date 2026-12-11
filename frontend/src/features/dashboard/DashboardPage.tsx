import { IndianRupee, Package, ReceiptText, TrendingUp, Upload } from "lucide-react";
import { Link } from "react-router-dom";

import { PageHeader } from "../../components/common/PageHeader";

const kpis = [
  { label: "Revenue", icon: IndianRupee },
  { label: "Orders", icon: ReceiptText },
  { label: "Average order value", icon: TrendingUp },
  { label: "Low-stock items", icon: Package },
];

export function DashboardPage() {
  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Your key numbers, calculated from validated data only."
      />

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {kpis.map(({ label, icon: Icon }) => (
          <article key={label} className="rounded-2xl border border-line bg-card p-4">
            <div className="flex items-center justify-between text-muted">
              <p className="text-xs">{label}</p>
              <Icon size={16} aria-hidden="true" />
            </div>
            <p className="mt-3 text-2xl font-semibold" aria-label={`${label}: no data yet`}>
              —
            </p>
            <p className="mt-1 text-xs text-muted">No data yet</p>
          </article>
        ))}
      </div>

      <section className="mt-4 grid place-items-center rounded-2xl border border-line bg-card px-6 py-14 text-center">
        <div className="max-w-sm">
          <h2 className="text-lg font-semibold">Upload your first sales file</h2>
          <p className="mt-2 text-sm text-muted">
            Once a CSV or Excel file passes validation, sales trends and KPIs appear here, each
            traceable to its source rows.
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
    </>
  );
}
