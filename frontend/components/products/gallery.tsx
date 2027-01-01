"use client";

import { useState } from "react";

import type { View } from "@/lib/devices";

import { ProductImage } from "./product-image";
import { isIllustrated, type Pictured } from "@/lib/pictured";

const VIEWS: { view: View; label: string }[] = [
  { view: "back", label: "Back" }, { view: "front", label: "Front" }, { view: "edge", label: "Side" }, { view: "detail", label: "Detail" },
];
const SHOWN = 8;

/** Every picture the listing has, or the drawn views of a sample phone. */
export function Gallery({ product }: { product: Pictured & { images: { url: string }[] } }) {
  const [chosen, setChosen] = useState(0);
  const drawn = isIllustrated(product);
  const pictures: { key: string; label: string; src?: string; view?: View }[] = drawn
    ? VIEWS.map(({ view, label }) => ({ key: view, label, view }))
    : product.images.slice(0, SHOWN).map(({ url }, index) => ({ key: url, label: `Picture ${index + 1}`, src: url }));
  const shown = pictures[chosen];
  return (
    <div>
      <div className="fit fit-shown aspect-square overflow-hidden [--fit-arm:1.25rem] [--fit-rest:1.25rem] bg-paper sm:aspect-[5/4] lg:aspect-[1/1.02]">
        <div key={shown?.key} className="drop-in size-full"><ProductImage product={product} src={shown?.src} view={shown?.view} sizes="(min-width: 64rem) 55vw, 100vw" eager /></div>
      </div>
      {pictures.length > 1 && (
        <div className="mt-3 flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
          <div role="group" aria-label="Views" className="flex flex-wrap gap-2.5">
            {pictures.map((item, index) => (
              <button key={item.key} type="button" aria-label={item.label} aria-pressed={chosen === index} onClick={() => setChosen(index)} className="group/thumb w-16 text-caption text-charcoal aria-pressed:text-ink">
                <span className="block aspect-[4/5] overflow-hidden bg-paper transition-colors group-hover/thumb:bg-moss"><ProductImage product={product} src={item.src} view={item.view} sizes="4rem" decorative /></span>
                <span className="mt-1.5 block border-b border-transparent pb-1 leading-tight transition-colors group-aria-pressed/thumb:border-ink">{drawn ? item.label : <span aria-hidden="true" className="tabular-nums">{index + 1}</span>}</span>
              </button>
            ))}
          </div>
          {drawn && <p className="max-w-[30ch] text-caption text-charcoal">An illustration. The catalogue has no photograph of this phone.</p>}
        </div>
      )}
    </div>
  );
}
