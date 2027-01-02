import { ChevronIcon } from "@/components/common/icons";
import type { FilterStep } from "@/types/api";

/** What each requirement removed, and how much of that was only because a value is not listed. */
export function FilterEffects({ steps, size }: { steps: FilterStep[]; size: number }) {
  if (steps.length === 0) return null;
  return (
    <details className="group/effects text-sm">
      <summary className="inline-flex min-h-9 items-center gap-1.5 text-charcoal transition-colors hover:text-ink">
        How your requirements were applied <ChevronIcon className="size-3.5 transition-transform group-open/effects:rotate-180" />
      </summary>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full max-w-2xl border-collapse text-left tabular-nums">
          <caption className="mb-2 text-left text-charcoal">
            Starting from {size.toLocaleString("en-IN")} products. One with no listed value cannot meet a requirement.
          </caption>
          <thead>
            <tr className="border-b border-ink/40">
              <th scope="col" className="font-medium py-1.5 pr-4">Requirement</th>
              <th scope="col" className="font-medium py-1.5 pr-4 text-right">Left</th>
              <th scope="col" className="font-medium py-1.5 pr-4 text-right">Removed</th>
              <th scope="col" className="font-medium py-1.5 text-right">Not listed</th>
            </tr>
          </thead>
          <tbody>
            {steps.map((step) => (
              <tr key={step.key} className="border-b border-hairline">
                <th scope="row" className="py-1.5 pr-4 font-normal">{step.label}</th>
                <td className="py-1.5 pr-4 text-right font-medium">{step.after.toLocaleString("en-IN")}</td>
                <td className="py-1.5 pr-4 text-right">{step.removed.toLocaleString("en-IN")}</td>
                <td className="py-1.5 text-right">{step.unknown.toLocaleString("en-IN")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
