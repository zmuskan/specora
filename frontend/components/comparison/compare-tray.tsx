"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { CloseIcon } from "@/components/common/icons";
import { ProductImage } from "@/components/products/product-image";
import { MAX_COMPARE, useShop } from "@/hooks/use-shop";

export function CompareTray() {
  const { compare, clearCompare, toggleCompare, assistantOpen } = useShop();
  const path = usePathname();
  if (compare.length === 0 || path === "/compare" || assistantOpen) return null;
  return (
    <aside aria-label="Phones to compare" className="fixed inset-x-0 bottom-0 z-20 border-t border-hairline bg-porcelain">
      <div className="page flex min-h-16 items-center gap-4 py-2">
        <ul className="flex min-w-0 flex-1 gap-2 sm:gap-6">
          {compare.map((item) => (
            <li key={item.id} className="flex min-w-0 items-center gap-2">
              <span className="hidden h-11 w-9 shrink-0 bg-paper sm:block"><ProductImage product={item} sizes="2.25rem" decorative /></span>
              <span className="hidden truncate text-sm font-medium md:block">{item.title}</span>
              <button type="button" aria-label={`Remove ${item.title}`} onClick={() => toggleCompare(item)} className="hidden size-9 items-center justify-center text-charcoal hover:text-ink sm:inline-flex"><CloseIcon className="size-4" /></button>
            </li>
          ))}
          <li className="self-center whitespace-nowrap text-sm text-charcoal md:hidden">{compare.length} of {MAX_COMPARE} chosen</li>
        </ul>
        <button type="button" onClick={clearCompare} className="text-link min-h-11 px-1 text-sm">Clear</button>
        {compare.length > 1 ? (
          <Link href={`/compare?ids=${compare.map((item) => encodeURIComponent(item.id)).join(",")}`} className="button-primary">Compare</Link>
        ) : (
          <span className="text-sm text-charcoal max-sm:hidden">Choose one more</span>
        )}
      </div>
    </aside>
  );
}
