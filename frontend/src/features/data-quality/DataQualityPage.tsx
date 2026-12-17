import { Upload } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { PageHeader } from "../../components/common/PageHeader";
import { useRun, useRuns } from "../../hooks/useDatasets";
import { formatDateTime } from "../../lib/format";
import { PipelineView } from "./PipelineView";
import { ReasonBreakdown } from "./ReasonBreakdown";
import { RemovedRowsTable } from "./RemovedRowsTable";

const description = "See exactly how your data was checked and cleaned.";

function EmptyState() {
  return (
    <section className="grid place-items-center rounded-2xl border border-line bg-card px-6 py-14 text-center">
      <div className="max-w-sm">
        <h2 className="text-lg font-semibold">Nothing to check yet</h2>
        <p className="mt-2 text-sm text-muted">
          Upload a sales file and its quality report appears here.
        </p>
        <Link
          to="/upload"
          className="mt-5 inline-flex items-center gap-2 rounded-lg bg-brand px-4 py-2 text-sm font-medium text-white hover:opacity-90"
        >
          <Upload size={16} aria-hidden="true" />
          Upload data
        </Link>
      </div>
    </section>
  );
}

export function DataQualityPage() {
  const { runId } = useParams();
  const requestedId = runId ? Number(runId) : null;

  const runs = useRuns();
  const requested = useRun(requestedId);
  const run = requestedId === null ? runs.data?.[0] : requested.data;

  const loading = requestedId === null ? runs.isPending : requested.isPending;
  const failedToLoad = requestedId === null ? runs.isError : requested.isError;

  return (
    <>
      <PageHeader title="Data quality" description={description} />

      {loading && <p className="text-sm text-muted">Loading…</p>}
      {failedToLoad && <p className="text-sm text-bad">Could not load this report.</p>}
      {!loading && !failedToLoad && !run && <EmptyState />}

      {run && (
        <div className="space-y-4">
          <p className="text-sm text-muted">
            <span className="font-medium text-ink">{run.filename}</span> ·{" "}
            {formatDateTime(run.started_at)}
          </p>

          {run.status === "failed" ? (
            <section className="rounded-2xl border border-bad/30 bg-card p-4 md:p-6">
              <h2 className="text-base font-semibold text-bad">This file could not be processed</h2>
              <p className="mt-2 text-sm">{run.error_message}</p>
            </section>
          ) : (
            <>
              <PipelineView run={run} />
              <div className="grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
                <ReasonBreakdown run={run} />
                <RemovedRowsTable run={run} />
              </div>
            </>
          )}
        </div>
      )}
    </>
  );
}
