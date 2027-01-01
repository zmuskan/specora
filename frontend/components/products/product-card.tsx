import Link from "next/link";
import type { ReactNode } from "react";

import type { ProductCard as Product, SpecValue } from "@/types/api";

import { ProductActions } from "./product-actions";
import { ProductImage } from "./product-image";
import { Stock } from "./stock";

const LEAD = ["ram_gb", "storage_gb", "battery_mah"];
const SHORT: Record<string, string> = { ram_gb: "RAM", storage_gb: "Storage", battery_mah: "Battery" };

/** "No" is shown in words, because "5G" with a muted style could be read as a yes. */
function summary(spec: SpecValue): string {
  if (spec.value === "Yes") return spec.label;
  if (spec.value === "No") return `No ${spec.label}`;
  return spec.value;
}

export function ProductCard({ product, children }: { product: Product; children?: ReactNode }) {
  const lead = product.highlights.filter((spec) => LEAD.includes(spec.key));
  const rest = product.highlights.filter((spec) => !LEAD.includes(spec.key));
  const missing = product.highlights.filter((spec) => !spec.listed).map((spec) => spec.label);
  return (
    <article className="flex h-full flex-col border border-line bg-card p-4 sm:p-5" aria-labelledby={`card-${product.id}`}>
      <ProductImage src={product.image_url} alt={product.title} className="mb-4 h-44" />
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-sm text-muted">{product.brand}</span>
        <Stock availability={product.availability} />
      </div>
      <h3 id={`card-${product.id}`} className="mt-1 text-xl font-bold leading-tight">
        <Link href={`/products/${product.id}`} className="hover:text-brand hover:underline">{product.title}</Link>
      </h3>
      <p className="mt-2"><span className="shelf-label text-xl">{product.price_display}</span></p>
      <dl className="mt-4 grid grid-cols-3 border-y border-line py-3">
        {lead.map((spec) => (
          <div key={spec.key} className="border-l border-line pl-2.5 first:border-l-0 first:pl-0">
            <dt className="text-xs text-muted">{SHORT[spec.key]}</dt>
            <dd className={spec.listed ? "font-bold tabular-nums [font-stretch:88%]" : "text-sm text-muted"}>{spec.value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-sm">{rest.filter((spec) => spec.listed).map(summary).join(", ")}</p>
      {missing.length > 0 && <p className="mt-1 text-sm text-muted">Not listed: {missing.join(", ")}</p>}
      {children}
      <div className="mt-auto pt-4"><ProductActions product={product} /></div>
    </article>
  );
}
