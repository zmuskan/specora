"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { MAX_COMPARE, useShop } from "@/hooks/use-shop";

export function CompareTray() {
  const { compare, clearCompare, assistantOpen } = useShop();
  const path = usePathname();
  if (compare.length === 0 || path === "/compare" || assistantOpen) return null;
  return (
    <aside aria-label="Phones to compare" className="fixed inset-x-0 bottom-0 z-20 border-t-2 border-brand bg-card">
      <div className="page flex items-center gap-3 py-2.5 pr-36 sm:pr-44">
        <p className="min-w-0 flex-1 text-sm">
          <span className="font-semibold">{compare.length} of {MAX_COMPARE} to compare</span>
          <span className="hidden truncate text-muted md:block">{compare.map((item) => item.title).join(", ")}</span>
        </p>
        <button type="button" onClick={clearCompare} className="text-link min-h-11 px-2 text-sm">Clear</button>
        {compare.length > 1 && (
          <Link href={`/compare?ids=${compare.map((item) => encodeURIComponent(item.id)).join(",")}`} className="button-primary">Compare</Link>
        )}
      </div>
    </aside>
  );
}
