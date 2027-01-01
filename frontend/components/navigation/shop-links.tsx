import Link from "next/link";

import { brandHref, categoryHref } from "@/lib/search-state";
import type { Brand, Category } from "@/types/api";

export type ShopLinksData = { brands: Brand[]; categories: Category[] };

const ROW = "flex min-h-11 items-center justify-between gap-4 border-b border-hairline transition-colors hover:border-ink";

/** Ways into the catalogue. Every entry comes from the data, so none leads to an empty shelf. */
export function ShopLinks({ brands, categories, onChoose }: ShopLinksData & { onChoose?: () => void }) {
  const lists = [
    { title: "What matters", items: categories.map((item) => ({ name: item.title, count: item.count, href: categoryHref(item) })), wide: true },
    { title: "Brands", items: brands.map((item) => ({ name: item.name, count: item.count, href: brandHref(item.name) })), wide: false },
  ];
  return lists.filter((list) => list.items.length > 0).map((list) => (
    <div key={list.title} className={list.wide ? "lg:col-span-2" : ""}>
      <h2 className="label mb-3">{list.title}</h2>
      <ul aria-label={list.title} className={list.wide ? "gap-x-10 lg:grid lg:grid-cols-2" : ""}>
        {list.items.map((item) => (
          <li key={item.name}>
            <Link href={item.href} onClick={onChoose} className={ROW}>
              {item.name}
              <span className="text-caption tabular-nums text-charcoal">{item.count}<span className="sr-only"> phones</span></span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  ));
}
