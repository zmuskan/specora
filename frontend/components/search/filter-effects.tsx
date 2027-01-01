import type { FilterStep } from "@/types/api";

/** What each requirement removed, and how much of that was only because a value is not listed. */
export function FilterEffects({ steps, size }: { steps: FilterStep[]; size: number }) {
  if (steps.length === 0) return null;
  return (
    <details className="text-sm">
      <summary className="inline-flex min-h-9 items-center font-semibold text-brand">How your requirements were applied</summary>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full max-w-2xl border-collapse text-left tabular-nums">
          <caption className="mb-2 text-left text-muted">
            Starting from {size} phones. A phone with no listed value cannot meet a requirement.
          </caption>
          <thead>
            <tr className="border-b border-ink">
              <th scope="col" className="py-1.5 pr-4">Requirement</th>
              <th scope="col" className="py-1.5 pr-4 text-right">Left</th>
              <th scope="col" className="py-1.5 pr-4 text-right">Removed</th>
              <th scope="col" className="py-1.5 text-right">Not listed</th>
            </tr>
          </thead>
          <tbody>
            {steps.map((step) => (
              <tr key={step.key} className="border-b border-line">
                <th scope="row" className="py-1.5 pr-4 font-normal">{step.label}</th>
                <td className="py-1.5 pr-4 text-right font-semibold">{step.after}</td>
                <td className="py-1.5 pr-4 text-right">{step.removed}</td>
                <td className="py-1.5 text-right">{step.unknown}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
