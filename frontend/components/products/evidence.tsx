import { ChevronIcon } from "@/components/common/icons";
import type { GroundedAnswer } from "@/types/api";

/** The catalogue values behind an answer, and the row each came from. */
export function Evidence({ answer }: { answer: GroundedAnswer }) {
  if (answer.evidence.length === 0) return null;
  const guide = answer.evidence.every((item) => item.field === "guide");
  return (
    <details className="group/evidence text-caption">
      <summary className="inline-flex min-h-9 items-center gap-1.5 text-charcoal transition-colors hover:text-ink">
        Where this comes from <ChevronIcon className="size-3.5 transition-transform group-open/evidence:rotate-180" />
      </summary>
      <ul className="space-y-2 border-l border-grey/50 pb-1 pl-3 text-charcoal">
        {answer.evidence.map((item) => (
          <li key={item.id}>
            {guide ? (
              <>Specora guide: {item.label}. Basis: {item.source_record}.</>
            ) : (
              <>
                <span className="text-ink">{item.product_name}, {item.label}: {item.value}</span>
                <br />
                Catalogue record {item.source_record}
              </>
            )}
          </li>
        ))}
      </ul>
    </details>
  );
}
