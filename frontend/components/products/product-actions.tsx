"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { FitIcon } from "@/components/common/icons";
import { toCompareItem, useShop } from "@/hooks/use-shop";
import type { ProductCard } from "@/types/api";

type Product = Pick<ProductCard, "id" | "title" | "price" | "availability" | "category" | "image_url">;

export function AddToCart({ product, primary = false }: { product: Product; primary?: boolean }) {
  const { addToCart } = useShop();
  const [state, setState] = useState<"idle" | "adding" | "added">("idle");
  // A reference catalogue says nothing about price or stock. Its products can still be kept in the cart as choices.
  const unpriced = product.availability === "unknown" && product.price === null;
  const buyable = unpriced || (product.availability === "in_stock" && product.price !== null);

  useEffect(() => {
    if (state !== "added") return;
    const timer = setTimeout(() => setState("idle"), 2200);
    return () => clearTimeout(timer);
  }, [state]);

  async function add() {
    setState("adding");
    setState((await addToCart(product.id, product.title)) ? "added" : "idle");
  }

  return (
    <button
      type="button" onClick={add} disabled={!buyable || state === "adding"} aria-busy={state === "adding"}
      aria-label={buyable ? `Add ${product.title} to cart` : undefined}
      className={`${primary ? "button-primary min-h-13" : "button-quiet"} w-full px-2`}
    >
      {!buyable ? "Not available" : state === "adding" ? "Adding…" : state === "added" ? <span className="tick">Added</span> : "Add to cart"}
    </button>
  );
}

/** What the cart already holds of this product, so adding it twice is a choice. */
export function InCart({ id }: { id: string }) {
  const { cart } = useShop();
  const held = cart?.items.find((line) => line.product.id === id)?.quantity ?? 0;
  if (held === 0) return null;
  return <p className="mt-3 text-sm tabular-nums">{held} in your cart. <Link href="/cart" className="text-link">View cart</Link></p>;
}

/** The corner marks close around the product when it is chosen. */
export function CompareToggle({ product, primary = false }: { product: Product; primary?: boolean }) {
  const { compare, toggleCompare } = useShop();
  const selected = compare.some((item) => item.id === product.id);
  return (
    <button
      type="button" aria-pressed={selected} aria-label={`Compare ${product.title}`}
      onClick={() => toggleCompare(toCompareItem(product))}
      className={primary ? "button-quiet min-h-13 w-full" : "inline-flex min-h-11 w-full items-center justify-center gap-2 text-sm font-medium transition-colors hover:text-forest"}
    >
      <FitIcon on={selected} className={`size-4 ${selected ? "text-forest" : "text-charcoal"}`} />
      {selected ? "Comparing" : "Compare"}
    </button>
  );
}
