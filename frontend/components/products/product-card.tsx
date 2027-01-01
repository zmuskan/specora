import Link from "next/link";
import type { ReactNode } from "react";

import { modelName } from "@/lib/brand";
import type { ProductCard as Product } from "@/types/api";

import { FitStage } from "./fit-stage";
import { Price } from "./price";
import { AddToCart, CompareToggle } from "./product-actions";
import { ProductImage } from "./product-image";
import { Stock } from "./stock";

const SPECS: Record<string, string> = { ram_gb: "RAM", storage_gb: "Storage", battery_mah: "Battery" };
const SIZES = "(min-width: 80rem) 22rem, (min-width: 48rem) 33vw, 50vw";

type Props = { product: Product; reason?: string; best?: boolean; lead?: boolean; eager?: boolean; children?: ReactNode };

/** `reason` says in a few words why the phone is on this shelf. `best` marks the first answer to a search.
 * `lead` is the wide card that opens a row, seen closer up. */
export function ProductCard({ product, reason, best, lead = false, eager, children }: Props) {
  const specs = product.highlights.filter((spec) => spec.key in SPECS);
  return (
    <article className="group/card @container relative flex h-full flex-col" aria-labelledby={`card-${product.id}`}>
      <FitStage id={product.id} best={best} wide={lead}>
        <ProductImage product={product} view={lead ? "detail" : "back"} sizes={lead ? "(min-width: 64rem) 50vw, 100vw" : SIZES} decorative eager={eager} className="transition-transform duration-700 ease-settle motion-safe:group-hover/card:-translate-y-1.5" />
        {best && <span className="absolute bottom-3 left-1/2 -translate-x-1/2 whitespace-nowrap bg-paper px-2.5 text-caption font-medium text-forest transition-colors duration-500 group-hover/card:bg-moss">Closest fit</span>}
      </FitStage>
      <div className={`flex flex-col pt-4 ${lead ? "" : "flex-1"}`}>
        {reason && <p className="mb-2.5 font-serif text-lg italic leading-tight">{reason}</p>}
        <div className="flex flex-wrap items-baseline justify-between gap-x-3">
          <p className="text-caption text-charcoal">{product.brand}</p>
          {product.availability !== "in_stock" && <Stock availability={product.availability} />}
        </div>
        <div className="mt-0.5 flex flex-col gap-x-4 gap-y-0.5 @[15rem]:flex-row @[15rem]:items-baseline @[15rem]:justify-between">
          <h3 id={`card-${product.id}`} className="text-[1.0625rem] font-semibold leading-snug tracking-[-0.01em]">
            {/* The link covers the picture as well, so the large area is clickable. */}
            <Link href={`/products/${product.id}`} aria-label={product.title} className={`before:absolute before:inset-x-0 before:top-0 ${lead ? "before:h-2/3" : "before:aspect-[4/5]"}`}>
              {modelName(product.title, product.brand)}
            </Link>
          </h3>
          <Price value={product.price_display} />
        </div>
        <dl className="mt-3.5 grid gap-y-1 border-t border-hairline pt-3 @[15rem]:grid-cols-3">
          {specs.map((spec) => (
            <div key={spec.key} className="flex justify-between gap-2 @[15rem]:block">
              <dt className="text-xs leading-5 text-charcoal">{SPECS[spec.key]}</dt>
              <dd className={`text-caption tabular-nums ${spec.listed ? "font-medium" : "italic text-charcoal"}`}>{spec.value}</dd>
            </div>
          ))}
        </dl>
        {children}
        <div className="mt-auto grid items-center pt-4 @[15rem]:grid-cols-[3fr_2fr] @[15rem]:gap-2">
          <AddToCart product={product} />
          <CompareToggle product={product} />
        </div>
      </div>
    </article>
  );
}
