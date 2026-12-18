import { CheckCircle2, TriangleAlert } from "lucide-react";

import type { AssistantAnswer } from "../../services/api";

const toolNames: Record<string, string> = {
  get_kpis: "Revenue, orders and averages",
  get_top_products: "Top products",
  get_sales_by_category: "Sales by category",
  get_sales_trend: "Best and weakest days",
  get_data_coverage: "What data exists",
};

function Json({ value }: { value: unknown }) {
  return (
    <pre className="overflow-x-auto rounded-lg bg-paper p-3 text-xs leading-relaxed">
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}

export function AnswerCard({ answer }: { answer: AssistantAnswer }) {
  const modelLabel = answer.live_model ? `AI model: ${answer.provider}` : "Demo mode: scripted answers";
  return (
    <article className="rounded-2xl border border-line bg-card p-4 md:p-5">
      <p className="whitespace-pre-line text-sm leading-relaxed">{answer.answer}</p>

      {answer.used_data && answer.verified && (
        <p className="mt-3 flex items-start gap-2 rounded-lg bg-brand-soft px-3 py-2 text-xs text-good">
          <CheckCircle2 size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
          Every number in this answer was found in your data.
        </p>
      )}
      {!answer.verified && (
        <p
          role="alert"
          className="mt-3 flex items-start gap-2 rounded-lg bg-red-50 px-3 py-2 text-xs text-bad"
        >
          <TriangleAlert size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
          <span>
            Do not rely on these numbers: {answer.unverified_numbers.join(", ")} could not be found
            in your data. Open “Show your work” to see what the tools returned.
          </span>
        </p>
      )}

      <p className="mt-3 text-xs text-muted">{modelLabel}</p>

      {answer.steps.length > 0 && (
        <details className="mt-3 rounded-lg border border-line px-3 py-2">
          <summary className="cursor-pointer text-sm font-medium text-brand">Show your work</summary>
          <ol className="mt-3 space-y-4">
            {answer.steps.map((step, index) => (
              <li key={index}>
                <p className="text-sm font-medium">
                  {index + 1}. {toolNames[step.tool] ?? step.tool}
                  <span className="ml-2 font-mono text-xs font-normal text-muted">{step.tool}</span>
                </p>
                <p className="mt-2 text-xs text-muted">Asked with</p>
                <Json value={step.args} />
                <p className="mt-2 text-xs text-muted">Your data returned</p>
                <Json value={step.result} />
              </li>
            ))}
          </ol>
        </details>
      )}
    </article>
  );
}
