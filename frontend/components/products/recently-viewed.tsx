"use client";

import Link from "next/link";
import { useEffect } from "react";

import { SectionHeading } from "@/components/common/section-heading";
import { remember, useRecent, type RecentItem } from "@/hooks/use-recent";
import { modelName } from "@/lib/brand";

import { ProductImage } from "./product-image";

export function RememberView({ id, title, brand, category, image_url }: RecentItem) {
  useEffect(() => remember({ id, title, brand, category, image_url }), [id, title, brand, category, image_url]);
  return null;
}

export function RecentlyViewed() {
  const items = useRecent();
  if (items.length === 0) return null;
  return (
    <section className="page section">
      <SectionHeading title="Recently viewed" />
      <ul className="mt-7 grid grid-cols-3 gap-x-3 gap-y-7 sm:gap-x-5 lg:grid-cols-6">
        {items.map((item) => (
          <li key={item.id}>
            <Link href={`/products/${item.id}`} className="group/recent block">
              <span className="block aspect-[4/5] overflow-hidden bg-paper transition-colors duration-500 group-hover/recent:bg-moss"><ProductImage product={item} sizes="(min-width: 64rem) 14rem, 33vw" decorative /></span>
              <span className="mt-2.5 block text-caption text-charcoal">{item.brand}</span>
              <span className="line-clamp-2 text-sm font-semibold leading-snug">{modelName(item.title, item.brand)}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
