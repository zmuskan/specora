import Link from "next/link";

import { brandKey } from "@/lib/brand";
import { brandHref } from "@/lib/search-state";
import type { Brand } from "@/types/api";

const TILE = "flex min-h-20 flex-col justify-between p-3 hover:underline";
const NAME = "text-xl font-extrabold leading-none [font-stretch:80%]";

export function BrandTiles({ brands, total }: { brands: Brand[]; total: number }) {
  if (brands.length === 0) return null;
  return (
    <div>
      <h2 className="text-lg font-bold">Shop by brand</h2>
      <ul className="mt-3 grid grid-cols-2 gap-2">
        {brands.slice(0, 7).map((brand) => (
          <li key={brand.name}>
            <Link href={brandHref(brand.name)} data-brand={brandKey(brand.name)} className={TILE}>
              <span className={NAME}>{brand.name}</span>
              <span className="text-sm tabular-nums">{brand.count} {brand.count === 1 ? "phone" : "phones"}</span>
            </Link>
          </li>
        ))}
        <li>
          <Link href="/search" className={`${TILE} bg-ink text-white`}>
            <span className={NAME}>All phones</span>
            <span className="text-sm tabular-nums">{total} phones</span>
          </Link>
        </li>
      </ul>
    </div>
  );
}
