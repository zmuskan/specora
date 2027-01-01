"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { CloseIcon, PlusIcon } from "@/components/common/icons";
import { Evidence } from "@/components/products/evidence";
import { Price } from "@/components/products/price";
import { AddToCart } from "@/components/products/product-actions";
import { ProductImage } from "@/components/products/product-image";
import { isIllustrated, ILLUSTRATION_NOTE } from "@/lib/pictured";
import { Stock } from "@/components/products/stock";
import { useLastSearch } from "@/components/search/back-to-results";
import { MAX_COMPARE, toCompareItem, useShop } from "@/hooks/use-shop";
import { modelName } from "@/lib/brand";
import { compareHref } from "@/lib/compare";
import { CAVEATS, groupSpecs } from "@/lib/spec-groups";
import type { CompareResponse } from "@/types/api";

type Row = CompareResponse["rows"][number];

const NOT_LISTED = "Not listed";
/** Only where one direction is plainly a measure and not a verdict. Megapixels, RAM, watts and thread count are left alone. */
const MARKS: Record<string, { word: string; pick: (values: number[]) => number }> = {
  price: { word: "Lowest", pick: (values) => Math.min(...values) },
  weight_g: { word: "Lightest", pick: (values) => Math.min(...values) },
  weight_kg: { word: "Lightest", pick: (values) => Math.min(...values) },
  width_cm: { word: "Narrowest", pick: (values) => Math.min(...values) },
  capacity_l: { word: "Largest", pick: (values) => Math.max(...values) },
  storage_gb: { word: "Most", pick: (values) => Math.max(...values) },
  battery_mah: { word: "Largest", pick: (values) => Math.max(...values) },
};

/** The word to show beside each value, if any. Nothing is marked while a value is missing or all are equal. */
function marks(row: Row): (string | null)[] {
  const mark = MARKS[row.key];
  if (!mark || !row.differs || row.values.includes(NOT_LISTED)) return row.values.map(() => null);
  // Values over a kilogram are shown in kg and the rest in g, so both are read in grams.
  const numbers = row.values.map((value) => Number(value.replace(/[^\d.]/g, "")) * (/\bkg\b/.test(value) ? 1000 : 1));
  const best = mark.pick(numbers);
  return numbers.map((number) => (number === best ? mark.word : null));
}

export function CompareTable({ data }: { data: CompareResponse }) {
  const { setCompare } = useShop();
  const lastSearch = useLastSearch();
  const [onlyDifferences, setOnlyDifferences] = useState(false);
  const { products } = data;
  // A comparison opened from a link or by Shoppie becomes the shopper's own list, so "Add another" adds to it.
  useEffect(() => setCompare(data.products.map(toCompareItem)), [data, setCompare]);
  // A row with nothing in it is named once below the table instead.
  const blank = data.rows.filter((row) => row.values.every((value) => value === NOT_LISTED));
  const groups = groupSpecs(data.rows.filter((row) => !blank.includes(row) && (row.differs || !onlyDifferences)))
    .map((group) => ({ ...group, specs: group.specs.filter((row) => row.key !== "availability") }))
    .filter((group) => group.specs.length > 0);
  const without = (id: string) => products.filter((product) => product.id !== id);
  const sticky = "sticky left-0 z-10 bg-porcelain pr-3 text-left font-normal sm:pr-6";
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-x-8">
        <label className="flex min-h-11 w-fit items-center gap-3 text-sm font-medium">
          <input type="checkbox" className="check" checked={onlyDifferences} onChange={(event) => setOnlyDifferences(event.target.checked)} />
          Show only differences
        </label>
        {products.length < MAX_COMPARE && <Link href={lastSearch ?? "/search"} className="inline-flex min-h-11 items-center gap-2 text-sm font-medium transition-colors hover:text-forest"><PlusIcon className="size-4" />Add another</Link>}
      </div>
      {products.length > 2 && <p className="text-caption text-charcoal sm:hidden">Swipe the table sideways for the third product.</p>}
      <div className="mt-3 overflow-x-auto" tabIndex={0} role="region" aria-label="Comparison table">
        <table className={`w-full table-fixed border-collapse text-left ${products.length > 2 ? "min-w-[30rem] sm:min-w-[38rem]" : ""}`}>
          <colgroup><col className="w-24 sm:w-[22%]" />{products.map((product) => <col key={product.id} />)}</colgroup>
          <thead>
            <tr className="align-top">
              <td className={sticky} />
              {products.map((product) => (
                <th key={product.id} scope="col" className="px-1.5 pb-6 font-normal sm:px-3">
                  <div>
                    <div className="fit fit-shown aspect-[4/5] max-h-80 w-full overflow-hidden bg-paper max-sm:[--fit-rest:0.5rem]"><ProductImage product={product} sizes="(min-width: 48rem) 26rem, 50vw" decorative /></div>
                  </div>
                  <div className="mt-3 flex items-center justify-between gap-2">
                    <span className="text-caption text-charcoal">{product.brand}</span>
                    <Link
                      href={compareHref(without(product.id))} aria-label={`Remove ${product.title} from the comparison`}
                      onClick={() => setCompare(without(product.id).map(toCompareItem))}
                      className="-mr-2.5 inline-flex size-11 items-center justify-center text-charcoal transition-colors hover:text-ink"
                    >
                      <CloseIcon className="size-4.5" />
                    </Link>
                  </div>
                  <Link href={`/products/${product.id}`} aria-label={product.title} className={`block font-serif leading-tight tracking-[-0.01em] transition-colors hover:text-forest ${modelName(product.title, product.brand).length > 34 ? "line-clamp-4 text-base sm:text-xl" : "text-xl sm:text-[1.75rem]"}`}>{modelName(product.title, product.brand)}</Link>
                  <span className="mt-2 flex flex-wrap items-baseline gap-x-4">{product.price !== null && <><Price value={product.price_display} /><Stock availability={product.availability} /></>}</span>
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
        {blank.length > 0 && `Not listed for any of these: ${blank.map((row) => row.label.toLowerCase()).join(", ")}. `}
        Values in bold differ. “Not listed” means the catalogue has no value, not that the product lacks the feature.{products.some(isIllustrated) && ` ${ILLUSTRATION_NOTE}`}
      </p>
      {data.summary.claims.length > 0 && (
        <section className="mt-14 grid gap-x-12 gap-y-3 border-y border-hairline py-6 lg:grid-cols-12">
          <h2 className="font-semibold lg:col-span-3">What sets them apart</h2>
          <div className="lg:col-span-9">
            <ul className="space-y-1.5">{data.summary.claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}</ul>
            <div className="mt-1.5"><Evidence answer={data.summary} /></div>
          </div>
        </section>
      )}
    </>
  );
}
