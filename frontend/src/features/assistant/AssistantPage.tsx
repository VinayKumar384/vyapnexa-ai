import { useMutation } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { PageHeader } from "../../components/common/PageHeader";
import { api, type AssistantAnswer } from "../../services/api";
import { AnswerCard } from "./AnswerCard";

const suggestions = [
  "What is my revenue?",
  "What were my top 5 products?",
  "Show sales by category",
  "Which was my best day?",
  "Revenue in the last 30 days",
];

type Turn = { question: string; answer?: AssistantAnswer; error?: string };

export function AssistantPage() {
  const [text, setText] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const mutation = useMutation({ mutationFn: api.ask });
  const formRef = useRef<HTMLFormElement>(null);

  // Keep the question box in view as the conversation grows.
  useEffect(() => {
    if (turns.length > 0) formRef.current?.scrollIntoView?.({ block: "end", behavior: "smooth" });
  }, [turns]);

  async function send(question: string) {
    const trimmed = question.trim();
    if (!trimmed || mutation.isPending) return;
    setText("");
    setTurns((previous) => [...previous, { question: trimmed }]);
    try {
      const answer = await mutation.mutateAsync(trimmed);
      setTurns((previous) => previous.map((t, i) => (i === previous.length - 1 ? { ...t, answer } : t)));
    } catch (error) {
      const message = error instanceof Error ? error.message : "Something went wrong.";
      setTurns((previous) => previous.map((t, i) => (i === previous.length - 1 ? { ...t, error: message } : t)));
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void send(text);
  }

  return (
    <>
      <PageHeader
        title="AI assistant"
        description="Ask in plain language. Numbers come from tested calculations on your data, never from the AI's memory."
      />

      <div className="space-y-4">
        {turns.length === 0 && (
          <section className="rounded-2xl border border-line bg-card p-4 md:p-5">
            <h2 className="text-base font-semibold">Try asking</h2>
            <div className="mt-3 flex flex-wrap gap-2">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => void send(suggestion)}
                  className="rounded-full border border-line bg-paper px-3 py-1.5 text-xs font-medium hover:bg-brand-soft"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </section>
        )}

        {turns.map((turn, index) => (
          <div key={index} className="space-y-2">
            <p className="ml-auto w-fit max-w-[85%] rounded-2xl bg-brand px-4 py-2 text-sm text-white">
              {turn.question}
            </p>
            {turn.answer && <AnswerCard answer={turn.answer} />}
            {turn.error && (
              <p role="alert" className="rounded-xl border border-line bg-card p-4 text-sm text-bad">
                {turn.error}
              </p>
            )}
            {!turn.answer && !turn.error && (
              <p className="text-sm text-muted" role="status">
                Looking at your data…
              </p>
            )}
          </div>
        ))}
      </div>

      <form ref={formRef} onSubmit={onSubmit} className="mt-6 flex gap-2 scroll-mb-24">
        <label htmlFor="question" className="sr-only">
          Your question
        </label>
        <input
          id="question"
          value={text}
          onChange={(event) => setText(event.target.value)}
          maxLength={500}
          placeholder="Ask about your sales…"
          className="min-w-0 flex-1 rounded-xl border border-line bg-card px-4 py-3 text-sm shadow-sm focus:outline-2 focus:outline-brand"
        />
        <button
          type="submit"
          disabled={!text.trim() || mutation.isPending}
          className="inline-flex items-center gap-2 rounded-xl bg-brand px-4 py-3 text-sm font-medium text-white disabled:opacity-50"
        >
          <Send size={16} aria-hidden="true" />
          Ask
        </button>
      </form>
    </>
  );
}
