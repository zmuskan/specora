import Link from "next/link";

import { brandHref, categoryHref } from "@/lib/search-state";
import type { Brand, Category } from "@/types/api";

export type ShopLinksData = { brands: Brand[]; categories: Category[] };

const ROW = "flex min-h-10 items-center justify-between gap-4 border-b border-hairline transition-colors hover:border-ink";
const BRANDS = 8;

/** Ways into the catalogue. Every entry comes from the data, so none leads to an empty shelf. */
export function ShopLinks({ brands, categories, onChoose }: ShopLinksData & { onChoose?: () => void }) {
  const groups = [...new Set(categories.map((item) => item.group))].map((group) => ({
    title: group,
    items: categories.filter((item) => item.group === group).map((item) => ({ name: item.label, count: item.count, href: categoryHref(item) })),
  }));
  const lists = [...groups, { title: "Brands", items: brands.slice(0, BRANDS).map((item) => ({ name: item.name, count: item.count, href: brandHref(item.name) })) }];
  return lists.filter((list) => list.items.length > 0).map((list) => (
    <div key={list.title} className="break-inside-avoid pb-8">
      <h2 className="label mb-2.5">{list.title}</h2>
      <ul aria-label={list.title}>
        {list.items.map((item) => (
          <li key={item.name}>
            <Link href={item.href} onClick={onChoose} className={ROW}>
              {item.name}
              <span className="text-caption tabular-nums text-charcoal">{item.count.toLocaleString("en-IN")}<span className="sr-only"> products</span></span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  ));
}
