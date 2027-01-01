"use client";

import Link from "next/link";
import { useState } from "react";

import { CloseIcon, PlusIcon } from "@/components/common/icons";
import { Evidence } from "@/components/products/evidence";
import { Price } from "@/components/products/price";
import { AddToCart } from "@/components/products/product-actions";
import { ILLUSTRATION_NOTE, ProductImage } from "@/components/products/product-image";
import { Stock } from "@/components/products/stock";
import { MAX_COMPARE, useShop } from "@/hooks/use-shop";
import { modelName } from "@/lib/brand";
import { CAVEATS, groupSpecs } from "@/lib/spec-groups";
import type { CompareResponse } from "@/types/api";

type Row = CompareResponse["rows"][number];

const NOT_LISTED = "Not listed";
/** Only where one direction is plainly a measure and not a verdict. Megapixels, RAM and refresh rate are left alone. */
const MARKS: Record<string, { word: string; pick: (values: number[]) => number }> = {
  price: { word: "Lowest", pick: (values) => Math.min(...values) },
  weight_g: { word: "Lightest", pick: (values) => Math.min(...values) },
  storage_gb: { word: "Most", pick: (values) => Math.max(...values) },
  battery_mah: { word: "Largest", pick: (values) => Math.max(...values) },
};

/** The word to show beside each value, if any. Nothing is marked while a value is missing or all are equal. */
function marks(row: Row): (string | null)[] {
  const mark = MARKS[row.key];
  if (!mark || !row.differs || row.values.includes(NOT_LISTED)) return row.values.map(() => null);
  const numbers = row.values.map((value) => Number(value.replace(/[^\d.]/g, "")));
  const best = mark.pick(numbers);
  return numbers.map((number) => (number === best ? mark.word : null));
}

export function CompareTable({ data }: { data: CompareResponse }) {
  const { compare, toggleCompare } = useShop();
  const [onlyDifferences, setOnlyDifferences] = useState(false);
  const { products } = data;
  const groups = groupSpecs(onlyDifferences ? data.rows.filter((row) => row.differs) : data.rows)
    .map((group) => ({ ...group, specs: group.specs.filter((row) => row.key !== "availability") }))
    .filter((group) => group.specs.length > 0);
  const without = (id: string) => `/compare?ids=${products.filter((p) => p.id !== id).map((p) => encodeURIComponent(p.id)).join(",")}`;
  const sticky = "sticky left-0 z-10 bg-porcelain pr-3 text-left font-normal sm:pr-6";
  return (
    <>
      {data.summary.claims.length > 0 && (
        <section className="mb-10 grid gap-x-12 gap-y-3 border-y border-hairline py-6 lg:grid-cols-12">
          <h2 className="font-semibold lg:col-span-3">What sets them apart</h2>
          <div className="lg:col-span-9">
            <ul className="space-y-1.5">{data.summary.claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}</ul>
            <div className="mt-1.5"><Evidence answer={data.summary} /></div>
          </div>
        </section>
      )}
      <div className="flex flex-wrap items-center justify-between gap-x-8">
        <label className="flex min-h-11 w-fit items-center gap-3 text-sm font-medium">
          <input type="checkbox" className="check" checked={onlyDifferences} onChange={(event) => setOnlyDifferences(event.target.checked)} />
          Show only what differs
        </label>
        {products.length < MAX_COMPARE && <Link href="/search" className="inline-flex min-h-11 items-center gap-2 text-sm font-medium transition-colors hover:text-forest"><PlusIcon className="size-4" />Add a phone</Link>}
      </div>
      <div className="mt-3 overflow-x-auto" tabIndex={0} role="region" aria-label="Comparison table">
        <table className={`w-full table-fixed border-collapse text-left ${products.length > 2 ? "min-w-[30rem] sm:min-w-[38rem]" : ""}`}>
          <colgroup><col className="w-24 sm:w-[22%]" />{products.map((product) => <col key={product.id} />)}</colgroup>
          <thead>
            <tr className="align-top">
              <td className={sticky} />
              {products.map((product) => (
                <th key={product.id} scope="col" className="px-1.5 pb-6 font-normal sm:px-3">
                  <div className="relative">
                    <div className="aspect-[4/5] max-h-80 w-full overflow-hidden bg-paper"><ProductImage product={product} sizes="(min-width: 48rem) 26rem, 50vw" decorative /></div>
                    <Link
                      href={without(product.id)} aria-label={`Remove ${product.title} from the comparison`}
                      onClick={() => compare.some((item) => item.id === product.id) && toggleCompare({ id: product.id, title: product.title })}
                      className="absolute right-0 top-0 inline-flex size-11 items-center justify-center text-charcoal transition-colors hover:text-ink"
                    >
                      <CloseIcon className="size-4.5" />
                    </Link>
                  </div>
                  <span className="mt-4 block text-caption text-charcoal">{product.brand}</span>
                  <Link href={`/products/${product.id}`} aria-label={product.title} className="block font-serif text-xl leading-tight tracking-[-0.01em] transition-colors hover:text-forest sm:text-[1.75rem]">{modelName(product.title, product.brand)}</Link>
                  <span className="mt-2 flex flex-wrap items-baseline gap-x-4"><Price value={product.price_display} /><Stock availability={product.availability} /></span>
                  <span className="mt-4 block max-w-56"><AddToCart product={product} /></span>
                </th>
              ))}
            </tr>
          </thead>
          {groups.map((group) => (
            <tbody key={group.title}>
              <tr><th scope="rowgroup" colSpan={products.length + 1} className="border-b border-ink/70 pb-2.5 pt-8 text-left font-semibold"><span className="sticky left-0">{group.title}</span></th></tr>
              {group.specs.map((row) => {
                const words = marks(row);
                return (
                  <tr key={row.key} className="border-b border-hairline align-top">
                    <th scope="row" aria-label={row.label} className={`${sticky} py-3.5 text-caption text-charcoal sm:text-[0.9375rem]`}>
                      {row.label}
                      {CAVEATS[row.key] && <span className="block text-xs leading-snug max-sm:hidden">{CAVEATS[row.key]}</span>}
                    </th>
                    {row.values.map((value, index) => (
                      <td key={products[index]?.id} className={`px-1.5 py-3.5 tabular-nums sm:px-3 ${value === NOT_LISTED ? "italic text-charcoal" : row.differs ? "font-semibold" : "text-charcoal"}`}>
                        {value}{" "}
                        {words[index] && <span className="ml-1 inline-block font-sans text-xs font-medium text-forest">{words[index]}</span>}
                      </td>
                    ))}
                  </tr>
                );
              })}
            </tbody>
          ))}
        </table>
      </div>
      <p className="mt-6 max-w-[70ch] text-caption text-charcoal">
        Values in bold differ. “Not listed” means the catalogue has no value, not that the phone lacks the feature. {ILLUSTRATION_NOTE}
      </p>
    </>
  );
}
