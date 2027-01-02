import Link from "next/link";

import type { ProductDetail } from "@/types/api";

import { ProductImage } from "./product-image";

const SHOWN = 8;

/** The same design in other colours or sizes, each a record of its own. */
export function Versions({ product }: { product: ProductDetail }) {
  if (product.versions.length === 0) return null;
  return (
    <section aria-label="Other versions" className="mt-9">
      <h2 className="label">Also in the catalogue as</h2>
      <ul className="mt-3 flex flex-wrap gap-2">
        {product.versions.slice(0, SHOWN).map((item) => (
          <li key={item.id}>
            <Link href={`/products/${item.id}`} aria-label={item.title} title={item.name} className="block size-16 overflow-hidden border border-transparent bg-paper transition-colors hover:border-ink hover:bg-moss">
              <ProductImage product={item} sizes="4rem" decorative />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
