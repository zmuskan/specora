import Link from "next/link";
import type { ReactNode } from "react";

import { modelName } from "@/lib/brand";
import type { ProductCard as Product } from "@/types/api";

import { FitStage } from "./fit-stage";
import { Price } from "./price";
import { AddToCart, CompareToggle } from "./product-actions";
import { ProductImage } from "./product-image";
import { isIllustrated } from "@/lib/pictured";
import { Stock } from "./stock";

/** Shorter names for the few facts a card has room for. */
const SHORT: Record<string, string> = { ram_gb: "RAM", storage_gb: "Storage", battery_mah: "Battery", battery_hours: "Battery" };
const PHONE_SPECS = new Set(["ram_gb", "storage_gb", "battery_mah"]);
const SIZES = "(min-width: 80rem) 22rem, (min-width: 48rem) 33vw, 50vw";

type Props = { product: Product; reason?: string; best?: boolean; lead?: boolean; eager?: boolean; children?: ReactNode };

/** `reason` says in a few words why the product is on this shelf. `best` marks the first answer to a search.
 * `lead` is the wide card that opens a row. */
export function ProductCard({ product, reason, best, lead = false, eager, children }: Props) {
  const specs = product.highlights.filter((spec) => product.category !== "phones" || PHONE_SPECS.has(spec.key)).slice(0, 3);
  return (
    <article className="group/card @container relative flex h-full flex-col" aria-labelledby={`card-${product.id}`}>
      <FitStage id={product.id} best={best} wide={lead}>
        <ProductImage product={product} view={lead ? "detail" : "back"} sizes={lead ? "(min-width: 64rem) 50vw, 100vw" : SIZES} decorative eager={eager} className={`transition-transform duration-700 ease-settle motion-safe:group-hover/card:-translate-y-1.5 ${lead && !isIllustrated(product) ? "absolute inset-0" : ""}`} />
        {best && <span className="absolute bottom-3 left-1/2 -translate-x-1/2 whitespace-nowrap bg-paper px-2.5 text-caption font-medium text-forest transition-colors duration-500 group-hover/card:bg-moss">Closest fit</span>}
      </FitStage>
      <div className={`flex flex-col pt-4 ${lead ? "" : "flex-1"}`}>
        {reason && <p className="mb-2.5 font-serif text-lg italic leading-tight">{reason}</p>}
        <div className="flex flex-wrap items-baseline justify-between gap-x-3">
          <p className="text-caption text-charcoal">{product.brand}</p>
          {product.availability !== "in_stock" && !(product.availability === "unknown" && product.price === null) && <Stock availability={product.availability} />}
        </div>
        <div className="mt-0.5 flex flex-col gap-x-4 gap-y-0.5 @[15rem]:flex-row @[15rem]:items-baseline @[15rem]:justify-between">
          <h3 id={`card-${product.id}`} className="text-base font-semibold leading-snug tracking-[-0.01em]">
            {/* The link covers the picture as well, so the large area is clickable. */}
            <Link href={`/products/${product.id}`} aria-label={product.title} title={product.title} className={`before:absolute before:inset-x-0 before:top-0 ${lead ? "before:h-2/3" : "before:aspect-[4/5]"}`}>
              <span className="line-clamp-3">{modelName(product.title, product.brand)}</span>
            </Link>
          </h3>
          {product.price !== null && <Price value={product.price_display} />}
        </div>
        {specs.length > 0 && (
          <dl className="mt-3.5 border-t border-hairline pt-2.5">
            {specs.map((spec) => (
              <div key={spec.key} className="flex items-baseline justify-between gap-3 py-0.5">
                <dt className="text-caption text-charcoal">{SHORT[spec.key] ?? spec.label}</dt>
                <dd className={`text-right text-caption tabular-nums ${spec.listed ? "font-medium" : "italic text-charcoal"}`}>{spec.value}</dd>
              </div>
            ))}
          </dl>
        )}
        {children}
        <div className="mt-auto grid items-center pt-4 @[15rem]:grid-cols-[3fr_2fr] @[15rem]:gap-2">
          <AddToCart product={product} />
          <CompareToggle product={product} />
        </div>
      </div>
    </article>
  );
}
