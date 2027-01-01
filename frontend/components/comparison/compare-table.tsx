"use client";

import Link from "next/link";
import { useState } from "react";

import { Evidence } from "@/components/products/evidence";
import { ProductActions } from "@/components/products/product-actions";
import type { CompareResponse } from "@/types/api";

export function CompareTable({ data }: { data: CompareResponse }) {
  const [onlyDifferences, setOnlyDifferences] = useState(false);
  const rows = onlyDifferences ? data.rows.filter((row) => row.differs) : data.rows;
  return (
    <>
      {data.summary.claims.length > 0 && (
        <section className="border-l-4 border-brand bg-card p-5">
          <h2 className="text-lg font-bold">What&rsquo;s different</h2>
          <ul className="mt-2 space-y-1">{data.summary.claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}</ul>
          <Evidence answer={data.summary} />
        </section>
      )}
      <label className="mt-6 flex min-h-11 w-fit items-center gap-3 text-sm font-semibold">
        <input type="checkbox" className="size-5 accent-brand" checked={onlyDifferences} onChange={(event) => setOnlyDifferences(event.target.checked)} />
        Show only what differs
      </label>
      <div className="mt-2 overflow-x-auto border border-line bg-card" tabIndex={0} role="region" aria-label="Comparison table">
        <table className={`w-full border-collapse text-left ${data.products.length > 2 ? "min-w-[30rem]" : ""}`}>
          <thead>
            <tr className="border-b-2 border-ink align-top">
              <td className="sticky left-0 w-28 bg-card p-3 sm:w-48 sm:p-4" />
              {data.products.map((product) => (
                <th key={product.id} scope="col" className="p-3 sm:p-4">
                  <Link href={`/products/${product.id}`} className="text-lg font-bold leading-tight [font-stretch:88%] hover:text-brand hover:underline">{product.title}</Link>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.key} className="border-b border-line">
                <th scope="row" className="sticky left-0 bg-card p-3 text-sm font-normal text-muted sm:px-4">{row.label}</th>
                {row.values.map((value, index) => (
                  <td key={data.products[index]?.id} className={`p-3 tabular-nums sm:px-4 ${value === "Not listed" ? "text-muted" : row.differs ? "font-bold" : ""}`}>
                    {row.key === "price" && value !== "Not listed" ? <span className="shelf-label">{value}</span> : value}
                  </td>
                ))}
              </tr>
            ))}
            <tr>
              <td className="sticky left-0 bg-card" />
              {data.products.map((product) => <td key={product.id} className="p-3 sm:p-4"><ProductActions product={product} cartOnly /></td>)}
            </tr>
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-sm text-muted">“Not listed” means the catalogue has no value. It does not mean the phone lacks the feature.</p>
    </>
  );
}
