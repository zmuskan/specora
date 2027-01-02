"use client";

import Link from "next/link";
import { useState } from "react";

import { MinusIcon, PlusIcon } from "@/components/common/icons";
import { MessagePanel } from "@/components/common/message-panel";
import { Price } from "@/components/products/price";
import { IllustrationNote } from "@/components/products/illustration-note";
import { ProductImage } from "@/components/products/product-image";
import { useLastSearch } from "@/components/search/back-to-results";
import { useShop } from "@/hooks/use-shop";
import { api, ApiError } from "@/lib/api";
import { modelName } from "@/lib/brand";
import type { Cart } from "@/types/api";

export const MAX_QUANTITY = 10;

export function CartView() {
  const { cart, cartError, reloadCart, changeCart, say } = useShop();
  const [busy, setBusy] = useState(false);
  const lastSearch = useLastSearch();

  async function change(action: () => Promise<Cart>) {
    setBusy(true);
    try {
      await changeCart(action);
    } catch (error) {
      say(error instanceof ApiError ? error.message : "That didn't work. Please try again.");
      await reloadCart();
    }
    setBusy(false);
  }

  if (!cart) {
    return cartError ? (
      <MessagePanel title="We couldn't load your cart" actions={<button type="button" className="button-primary" onClick={() => void reloadCart()}>Try again</button>}>{cartError}</MessagePanel>
    ) : (
      <div role="status" aria-label="Loading your cart" className="skeleton h-48" />
    );
  }
  if (cart.items.length === 0) {
    return <MessagePanel title="Your cart is empty" actions={<Link href="/search" className="button-primary">Browse products</Link>}>When something feels right, keep it here while you decide.</MessagePanel>;
  }
  const unpriced = cart.subtotal === null;
  const step = "inline-flex size-11 items-center justify-center transition-colors hover:text-forest disabled:cursor-not-allowed disabled:text-grey";
  return (
    <div className="grid items-start gap-x-16 gap-y-12 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <div>
        <ul className="border-t border-hairline">
          {cart.items.map((line) => (
            <li key={line.id} className="grid grid-cols-[6rem_minmax(0,1fr)] gap-x-5 border-b border-hairline py-6 sm:grid-cols-[8rem_minmax(0,1fr)] sm:gap-x-8">
              <div className="aspect-[4/5] bg-paper"><ProductImage product={line.product} sizes="8rem" decorative /></div>
              <div className="flex flex-col">
                <div className="flex flex-wrap items-baseline justify-between gap-x-6">
                  <div>
                    <p className="text-caption text-charcoal">{line.product.brand}</p>
                    <Link href={`/products/${line.product.id}`} aria-label={line.product.title} className="text-[1.0625rem] font-semibold transition-colors hover:text-forest">{modelName(line.product.title, line.product.brand)}</Link>
                  </div>
                  {line.line_total !== null && <Price value={line.line_total_display} />}
                </div>
                {line.product.price !== null && <p className="mt-0.5 text-sm tabular-nums text-charcoal">{line.product.price_display} each</p>}
                {line.problem && !unpriced && <p className="mt-1 text-sm font-medium text-alert">{line.problem}</p>}
                <div className="mt-auto flex items-center justify-between gap-3 pt-4">
                  <div role="group" aria-label={`Quantity of ${line.product.title}`} className="flex items-center rounded-[2px] border border-grey/60">
                    <button type="button" aria-label="One fewer" className={step} disabled={busy || line.quantity <= 1} onClick={() => change(() => api.setQuantity(line.id, line.quantity - 1))}><MinusIcon className="size-4" /></button>
                    <span aria-live="polite" className="w-7 text-center text-sm font-semibold tabular-nums">{line.quantity}</span>
                    <button type="button" aria-label="One more" className={step} disabled={busy || line.quantity >= MAX_QUANTITY} onClick={() => change(() => api.setQuantity(line.id, line.quantity + 1))}><PlusIcon className="size-4" /></button>
                  </div>
                  <button type="button" aria-label={`Remove ${line.product.title}`} className="text-link min-h-11 px-1 text-sm" disabled={busy} onClick={() => change(() => api.removeFromCart(line.id))}>Remove</button>
                </div>
              </div>
            </li>
          ))}
        </ul>
        <IllustrationNote products={cart.items.map((line) => line.product)} className="mt-5" />
      </div>
      <aside className="border-t border-ink/70 pt-5 lg:sticky lg:top-28" aria-label="Summary">
        <h2 className="font-semibold">Summary</h2>
        <p className="mt-4 flex items-baseline justify-between"><span className="text-charcoal">Subtotal</span><span data-testid="subtotal"><Price value={cart.subtotal_display} size="page" listed={cart.subtotal !== null} /></span></p>
        <p className="mt-3 text-caption text-charcoal">
          {unpriced ? "This catalogue has no prices, so there is nothing to add up. Your cart keeps what you chose." : "Delivery and taxes aren’t worked out, because this demonstration doesn’t take orders."}
        </p>
        <Link href="/checkout" className="button-primary mt-6 min-h-13 w-full">Preview checkout</Link>
        <Link href={lastSearch ?? "/search"} className="button-quiet mt-2.5 min-h-13 w-full">Continue shopping</Link>
      </aside>
    </div>
  );
}
