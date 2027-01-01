import Link from "next/link";
import type { ReactNode } from "react";

import { brandKey, modelName } from "@/lib/brand";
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
    <article className="group/card relative flex h-full flex-col border border-line bg-card transition-colors hover:border-ink" aria-labelledby={`card-${product.id}`}>
      <ProductImage src={product.image_url} alt={product.title} className="h-48 border-b border-line p-4" />
      <div className="flex h-36 flex-col justify-between gap-2 p-4" data-brand={brandKey(product.brand)}>
        <div className="flex items-baseline justify-between gap-3 text-sm">
          <span className="font-semibold">{product.brand}</span>
          <Stock availability={product.availability} />
        </div>
        <div>
        <h3 id={`card-${product.id}`} className="text-[2rem] font-extrabold leading-[0.95] [font-stretch:76%]">
          {/* The link covers the name panel, so the large area is clickable. */}
          <Link href={`/products/${product.id}`} aria-label={product.title} className="decoration-2 underline-offset-4 before:absolute before:inset-x-0 before:top-0 before:h-36 group-hover/card:underline">
            {modelName(product.title, product.brand)}
          </Link>
        </h3>
        {product.lead_feature && <p className="mt-1.5 truncate text-sm">{product.lead_feature}</p>}
        </div>
      </div>
      <div className="flex flex-1 flex-col p-4">
        <p><span className="shelf-label text-2xl">{product.price_display}</span></p>
        <dl className="mt-4 grid grid-cols-3">
          {lead.map((spec) => (
            <div key={spec.key} className="border-l border-line pl-2.5 first:border-l-0 first:pl-0">
              <dt className="text-xs text-muted">{SHORT[spec.key]}</dt>
              <dd className={spec.listed ? "font-bold tabular-nums [font-stretch:86%]" : "text-sm text-muted"}>{spec.value}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-3 text-sm">{rest.filter((spec) => spec.listed).map(summary).join(", ")}</p>
        {missing.length > 0 && <p className="mt-1 text-sm text-muted">Not listed: {missing.join(", ")}</p>}
        {children}
        <div className="mt-auto pt-4"><ProductActions product={product} /></div>
      </div>
    </article>
  );
}
