import { FileSpreadsheet, Sparkles } from "lucide-react";
import { useState, type DragEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { PageHeader } from "../../components/common/PageHeader";
import { useLoadDemo, useRuns, useUploadFile } from "../../hooks/useDatasets";
import { formatDateTime } from "../../lib/format";
import { ApiError } from "../../services/api";
import { scoreTone } from "../data-quality/score";

const MAX_MB = 5;

export function UploadPage() {
  const navigate = useNavigate();
  const upload = useUploadFile();
  const demo = useLoadDemo();
  const runs = useRuns();
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const busy = upload.isPending || demo.isPending;
  const apiError = upload.error ?? demo.error;
  const message = localError ?? apiError?.message ?? null;
  const existingRunId = apiError instanceof ApiError ? apiError.existingRunId : null;

  function send(file: File | undefined) {
    if (!file) return;
    setLocalError(null);
    if (!/\.(csv|xlsx)$/i.test(file.name)) {
      setLocalError("Only .csv and .xlsx files are supported.");
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setLocalError(`The file is larger than ${MAX_MB} MB.`);
      return;
    }
    upload.mutate(file, { onSuccess: (run) => navigate(`/data-quality/${run.id}`) });
  }

  function onDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    send(event.dataTransfer.files[0]);
  }

  return (
    <>
      <PageHeader
        title="Upload data"
        description="Bring in a sales spreadsheet. Nothing is used until it passes validation."
      />

      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <label
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors focus-within:ring-2 focus-within:ring-brand ${
            dragging ? "border-brand bg-brand-soft" : "border-line bg-card hover:bg-brand-soft/40"
          } ${busy ? "pointer-events-none opacity-60" : ""}`}
        >
          <FileSpreadsheet size={32} className="text-brand" aria-hidden="true" />
          <span className="mt-3 text-base font-semibold">
            {upload.isPending ? "Checking your file…" : "Choose a file or drop it here"}
          </span>
          <span className="mt-1 text-sm text-muted">CSV or Excel (.xlsx), up to {MAX_MB} MB</span>
          <input
            type="file"
            accept=".csv,.xlsx"
            className="sr-only"
            disabled={busy}
            onChange={(event) => {
              send(event.target.files?.[0]);
              event.target.value = "";
            }}
          />
        </label>

        <section className="rounded-2xl border border-line bg-card p-5">
          <div className="flex items-center gap-2">
            <Sparkles size={18} className="text-saffron" aria-hidden="true" />
            <h2 className="text-base font-semibold">No file handy?</h2>
          </div>
          <p className="mt-2 text-sm text-muted">
            Try a sample kirana shop: about 3,000 sales lines from three months, with duplicates,
            bad dates and missing values mixed in on purpose.
          </p>
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              setLocalError(null);
              demo.mutate(undefined, { onSuccess: (run) => navigate(`/data-quality/${run.id}`) });
            }}
            className="mt-4 rounded-lg bg-brand px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50"
          >
            {demo.isPending ? "Loading demo…" : "Try the demo shop"}
          </button>
        </section>
      </div>

      {message && (
        <div role="alert" className="mt-4 rounded-xl border border-bad/30 bg-card p-4 text-sm">
          <p className="text-bad">{message}</p>
          {existingRunId !== null && (
            <Link
              to={`/data-quality/${existingRunId}`}
              className="mt-2 inline-block font-medium text-brand underline"
            >
              View the earlier results
            </Link>
          )}
        </div>
      )}

      <section className="mt-6">
        <h2 className="text-base font-semibold">Recent uploads</h2>
        {runs.data && runs.data.length > 0 ? (
          <ul className="mt-3 divide-y divide-line overflow-hidden rounded-2xl border border-line bg-card">
            {runs.data.map((run) => (
              <li key={run.id}>
                <Link
                  to={`/data-quality/${run.id}`}
                  className="flex items-center justify-between gap-3 px-4 py-3 text-sm hover:bg-paper"
                >
                  <span className="min-w-0">
                    <span className="block truncate font-medium">{run.filename}</span>
                    <span className="text-xs text-muted">{formatDateTime(run.started_at)}</span>
                  </span>
                  <span
                    className={`shrink-0 text-xs font-medium ${
                      run.status === "failed" ? "text-bad" : scoreTone(run.quality_score ?? 0).text
                    }`}
                  >
                    {run.status === "failed"
                      ? "Failed"
                      : `Score ${(run.quality_score ?? 0).toFixed(1)}`}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 text-sm text-muted">No uploads yet.</p>
        )}
      </section>
    </>
  );
}
