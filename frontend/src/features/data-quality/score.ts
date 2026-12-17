export type ScoreTone = { text: string; label: string };

/** One place decides what a quality score means, so every screen colors it the same way. */
export function scoreTone(score: number): ScoreTone {
  if (score >= 95) return { text: "text-good", label: "Excellent" };
  if (score >= 80) return { text: "text-warn", label: "Needs a look" };
  return { text: "text-bad", label: "Needs attention" };
}
