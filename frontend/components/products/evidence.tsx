import type { GroundedAnswer } from "@/types/api";

/** The catalogue values behind an answer, and the row each came from. */
export function Evidence({ answer, open = false }: { answer: GroundedAnswer; open?: boolean }) {
  if (answer.evidence.length === 0) return null;
  const guide = answer.evidence.every((item) => item.field === "guide");
  return (
    <details open={open} className="mt-2 text-sm">
      <summary className="inline-flex min-h-8 items-center font-semibold text-brand">Where this comes from</summary>
      <ul className="mt-1 space-y-1.5 border-l-2 border-line pl-3 text-muted">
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
