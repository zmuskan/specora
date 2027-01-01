"use client";

import type { ReactNode } from "react";

import { useShop } from "@/hooks/use-shop";

/** A card's picture area. The marks show on hover, and stay while the product is being compared. */
export function FitStage({ id, best = false, wide = false, children }: { id: string; best?: boolean; wide?: boolean; children: ReactNode }) {
  const { compare } = useShop();
  const on = best || compare.some((item) => item.id === id);
  return (
    <div className={`fit ${wide ? "min-h-72 flex-1 basis-0 max-lg:aspect-[6/5] max-lg:flex-none" : "aspect-[4/5]"} overflow-hidden bg-paper transition-colors duration-500 group-hover/card:bg-moss ${on ? "fit-on" : "group-hover/card:after:opacity-100 group-hover/card:after:inset-4"}`}>
      {children}
    </div>
  );
}
