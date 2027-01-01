import { CAVEATS, groupSpecs } from "@/lib/spec-groups";
import type { ProductDetail } from "@/types/api";

import { SpecRow } from "./spec-row";

export function Specifications({ product }: { product: ProductDetail }) {
  const groups = groupSpecs([
    ...product.specifications.filter((spec) => spec.key !== "availability"),
    ...Object.entries(product.other_attributes).map(([label, value]) => ({ key: label, label, value, listed: true })),
  ]);
  return (
    <section aria-label="Specifications" className="section">
      <h2 className="title">Specifications</h2>
      <div className="mt-8 gap-x-16 lg:columns-2">
        {groups.map((group) => (
          <div key={group.title} className="break-inside-avoid border-t border-ink/70 pb-10 pt-4">
            <h3 className="font-semibold">{group.title}</h3>
            <dl className="mt-2">
              {group.specs.map((spec) => <SpecRow key={spec.key} label={spec.label} value={spec.value} listed={spec.listed} />)}
            </dl>
            {group.specs.some((spec) => CAVEATS[spec.key] && spec.listed) && (
              <p className="mt-2.5 text-caption text-charcoal">{group.specs.flatMap((spec) => CAVEATS[spec.key] ?? []).join(". ")}.</p>
            )}
          </div>
        ))}
      </div>
      <p className="max-w-[70ch] text-caption text-charcoal">
        From catalogue record {product.source_record} ({product.source}). “Not listed” means the record has no value.
      </p>
    </section>
  );
}

/** Counts worked out by the API from listed values. */
export function WhyThisPhone({ product }: { product: ProductDetail }) {
  const sides = [
    { title: "Ahead on", items: product.strengths, empty: "No listed value stands out." },
    { title: "Worth checking", items: product.considerations, empty: "Nothing trails most phones here." },
  ];
  return (
    <section aria-label="Why this phone?" className="section grid gap-x-12 gap-y-8 border-t border-hairline pt-12 lg:grid-cols-12 lg:pt-16">
      <div className="lg:col-span-4">
        <h2 className="title">Why this phone?</h2>
        <p className="mt-3 max-w-[36ch] text-charcoal">Its listed values, counted against every other phone in the catalogue.</p>
      </div>
      {sides.map((side) => (
        <div key={side.title} className="lg:col-span-4">
          <h3 className="label border-b border-hairline pb-3.5">{side.title}</h3>
          {side.items.length > 0 ? (
            <ul>{side.items.map((item) => <li key={item} className="border-b border-hairline py-3">{item}</li>)}</ul>
          ) : (
            <p className="py-3 text-charcoal">{side.empty}</p>
          )}
        </div>
      ))}
    </section>
  );
}
