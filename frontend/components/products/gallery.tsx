"use client";

import { useState } from "react";

import type { View } from "@/lib/devices";

import { ProductImage } from "./product-image";

const VIEWS: { view: View; label: string }[] = [
  { view: "back", label: "Back" }, { view: "front", label: "Front" }, { view: "edge", label: "Side" }, { view: "detail", label: "Detail" },
];

/** A phone with its own photograph shows that alone, because the catalogue holds one per phone. */
export function Gallery({ product }: { product: { id: string; title: string; image_url?: string | null } }) {
  const [view, setView] = useState<View>("back");
  return (
    <div>
      <div className="fit fit-shown aspect-square overflow-hidden [--fit-arm:1.25rem] [--fit-rest:1.25rem] bg-paper sm:aspect-[5/4] lg:aspect-[1/1.02]">
        <div key={view} className="drop-in size-full"><ProductImage product={product} view={view} sizes="(min-width: 64rem) 55vw, 100vw" eager /></div>
      </div>
      {!product.image_url && (
        <div className="mt-3 flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
          <div role="group" aria-label="Views" className="flex gap-2.5">
            {VIEWS.map((item) => (
              <button key={item.view} type="button" aria-pressed={view === item.view} onClick={() => setView(item.view)} className="group/thumb w-16 text-caption text-charcoal aria-pressed:text-ink">
                <span className="block aspect-[4/5] overflow-hidden bg-paper transition-colors group-hover/thumb:bg-moss"><ProductImage product={product} view={item.view} sizes="4rem" decorative /></span>
                <span className="mt-1.5 block border-b border-transparent pb-1 leading-tight transition-colors group-aria-pressed/thumb:border-ink">{item.label}</span>
              </button>
            ))}
          </div>
          <p className="max-w-[30ch] text-caption text-charcoal">An illustration. The catalogue has no photograph of this phone.</p>
        </div>
      )}
    </div>
  );
}
