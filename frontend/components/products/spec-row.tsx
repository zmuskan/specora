import type { ReactNode } from "react";

/** A term and its value on one line. A missing value is set in italics so it never reads as a "No". */
export function SpecRow({ label, value, listed = true }: { label: string; value: ReactNode; listed?: boolean }) {
  return (
    <div className="flex items-baseline justify-between gap-6 border-b border-hairline py-3">
      <dt className="text-charcoal">{label}</dt>
      <dd className={`text-right tabular-nums ${listed ? "font-medium" : "italic text-charcoal"}`}>{value}</dd>
    </div>
  );
}
