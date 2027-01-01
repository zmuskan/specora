import { ChevronIcon } from "@/components/common/icons";
import { CAVEATS, groupSpecs } from "@/lib/spec-groups";
import { lowered } from "@/lib/words";
import type { ProductDetail } from "@/types/api";

import { SpecRow } from "./spec-row";

export function Specifications({ product }: { product: ProductDetail }) {
  const groups = groupSpecs([
    ...product.specifications.filter((spec) => spec.key !== "availability" && (product.category === "phones" || spec.listed)),
    ...Object.entries(product.other_attributes).map(([label, value]) => ({ key: label, label, value, listed: true })),
  ]);
  const blank = product.specifications.filter((spec) => !spec.listed && spec.key !== "availability");
  if (groups.length === 0) return null;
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
        From catalogue record {product.source_record} ({product.source_info.name}). {product.category === "phones" ? "“Not listed” means the record has no value." : blank.length > 0 && `Not listed here: ${blank.map((spec) => lowered(spec.label)).join(", ")}. That doesn’t mean the product lacks them.`}
      </p>
      <Reading product={product} />
    </section>
  );
}

/** Where each value was read, in the listing's own words. */
function Reading({ product }: { product: ProductDetail }) {
  const read = product.specifications.filter((spec) => product.attribute_sources[spec.key]);
  if (read.length === 0) return null;
  return (
    <details className="group/read mt-4 max-w-[70ch] text-sm">
      <summary className="inline-flex min-h-10 items-center gap-1.5 text-charcoal transition-colors hover:text-ink">Where each value was read <ChevronIcon className="size-3.5 transition-transform group-open/read:rotate-180" /></summary>
      <dl className="space-y-2.5 border-l border-grey/50 py-1 pl-4">
        {read.map((spec) => (
          <div key={spec.key}>
            <dt className="text-caption text-charcoal">{spec.label}: <span className="text-ink">{spec.value}</span></dt>
            <dd className="text-caption text-charcoal wrap-anywhere">“{product.attribute_sources[spec.key]}”</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}

/** The maker's own points. They are quoted, because nobody here has tested them. */
export function FromTheListing({ product }: { product: ProductDetail }) {
  if (product.features.length === 0) return null;
  return (
    <section aria-label="From the listing" className="section grid gap-x-12 gap-y-6 lg:grid-cols-12">
      <div className="lg:col-span-4">
        <h2 className="title">In the listing&rsquo;s words</h2>
        <p className="mt-3 max-w-[36ch] text-charcoal">What the seller wrote at the time. Specora hasn&rsquo;t tested it.</p>
      </div>
      <ul className="border-t border-hairline lg:col-span-8">
        {product.features.map((text) => <li key={text} className="max-w-[78ch] border-b border-hairline py-3 wrap-anywhere">{text}</li>)}
      </ul>
    </section>
  );
}

/** Credit for the record and its pictures, with the licence they are used under. */
export function Source({ product }: { product: ProductDetail }) {
  const { source_info: source } = product;
  if (!source.licence || !source.licence_url || !source.url) return null;
  return (
    <section aria-label="Source" className="section border-t border-hairline pt-6 text-caption text-charcoal">
      <p className="max-w-[90ch]">
        Record and pictures: Amazon.com, from <a href={source.url} rel="noreferrer" className="text-link">{source.name}</a>, used under{" "}
        <a href={source.licence_url} rel="license noreferrer" className="text-link">{source.licence}</a>. {source.changes}
        {product.grouped_listings > 1 && ` This record stands for ${product.grouped_listings.toLocaleString("en-IN")} listings of the same design.`}
        {product.source_url && <> Listing {product.source_record} was at <a href={product.source_url} rel="nofollow noreferrer" className="text-link">its original address</a>, which may have changed or gone.</>}
      </p>
    </section>
  );
}

/** Counts worked out by the API from listed values. */
export function WhyThisOne({ product }: { product: ProductDetail }) {
  const phone = product.category === "phones";
  if (!phone && product.strengths.length + product.considerations.length === 0) return null;
  const sides = [
    { title: "Ahead on", items: product.strengths, empty: "No listed value stands out." },
    { title: "Worth checking", items: product.considerations, empty: phone ? "Nothing trails most phones here." : "Nothing stands out." },
  ];
  return (
    <section aria-label="Why this one?" className="section grid gap-x-12 gap-y-8 border-t border-hairline pt-12 lg:grid-cols-12 lg:pt-16">
      <div className="lg:col-span-4">
        <h2 className="title">Why this one?</h2>
        <p className="mt-3 max-w-[36ch] text-charcoal">Its listed values, counted against {phone ? "every other phone" : "others of its kind"} in the catalogue.</p>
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
