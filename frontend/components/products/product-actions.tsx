"use client";

import { useState } from "react";

import { useShop } from "@/hooks/use-shop";
import type { ProductCard } from "@/types/api";

type Props = { product: Pick<ProductCard, "id" | "title" | "price" | "availability">; large?: boolean; cartOnly?: boolean };

export function ProductActions({ product, large = false, cartOnly = false }: Props) {
  const { addToCart, compare, toggleCompare } = useShop();
  const [busy, setBusy] = useState(false);
  const selected = compare.some((item) => item.id === product.id);
  const buyable = product.availability === "in_stock" && product.price !== null;

  async function add() {
    setBusy(true);
    await addToCart(product.id, product.title);
    setBusy(false);
  }

  return (
    <div className={`grid gap-2 ${cartOnly ? "max-w-44" : large ? "sm:grid-cols-2" : "grid-cols-2"}`}>
      {!cartOnly && <button
        type="button"
        className="button-quiet px-2 aria-pressed:border-brand aria-pressed:bg-tint aria-pressed:text-brand-dark"
        aria-pressed={selected}
        aria-label={`Compare ${product.title}`}
        onClick={() => toggleCompare({ id: product.id, title: product.title })}
      >
        {selected ? "Comparing" : "Compare"}
      </button>}
      <button type="button" className="button-primary px-2" disabled={!buyable || busy} onClick={add} aria-label={buyable ? `Add ${product.title} to cart` : undefined}>
        {buyable ? (busy ? "Adding…" : "Add to cart") : "Not available"}
      </button>
    </div>
  );
}
