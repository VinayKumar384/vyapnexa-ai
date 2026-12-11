import type { LucideIcon } from "lucide-react";

type ComingSoonProps = {
  icon: LucideIcon;
  phase: string;
  points: string[];
};

/** An honest placeholder: says what this screen will do and when, instead of faking it. */
export function ComingSoon({ icon: Icon, phase, points }: ComingSoonProps) {
  return (
    <section className="rounded-2xl border border-dashed border-line bg-card p-6 md:p-8">
      <div className="flex items-center gap-3">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-soft text-brand">
          <Icon size={20} aria-hidden="true" />
        </span>
        <p className="text-xs font-medium tracking-wide text-muted uppercase">Arrives in {phase}</p>
      </div>
      <ul className="mt-5 space-y-2 text-sm">
        {points.map((point) => (
          <li key={point} className="flex gap-2">
            <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-saffron" aria-hidden="true" />
            {point}
          </li>
        ))}
      </ul>
    </section>
  );
}
