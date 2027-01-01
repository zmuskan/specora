"use client";

import Link from "next/link";
import { useEffect } from "react";

import { remember, useRecent, type RecentItem } from "@/hooks/use-recent";
import { brandKey, modelName } from "@/lib/brand";

export function RememberView({ id, title, brand }: RecentItem) {
  useEffect(() => remember({ id, title, brand }), [id, title, brand]);
  return null;
}

export function RecentlyViewed() {
  const items = useRecent();
  if (items.length === 0) return null;
  return (
    <section className="page mt-14">
      <h2 className="text-2xl font-bold">Recently viewed</h2>
      <ul className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {items.map((item) => (
          <li key={item.id}>
            <Link
              href={`/products/${item.id}`}
              data-brand={brandKey(item.brand)}
              className="flex h-full min-h-24 flex-col justify-between gap-3 p-3 hover:underline"
            >
              <span className="text-xs font-semibold">{item.brand}</span>
              <span className="text-xl font-extrabold leading-none [font-stretch:76%]">{modelName(item.title, item.brand)}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
