"use client";

import Link from "next/link";
import { useState } from "react";

import { MessagePanel } from "@/components/common/message-panel";
import { useShop } from "@/hooks/use-shop";
import { api, ApiError } from "@/lib/api";
import type { Cart } from "@/types/api";

export const MAX_QUANTITY = 10;

export function CartView() {
  const { cart, cartError, reloadCart, setCart, say } = useShop();
  const [busy, setBusy] = useState(false);

  async function change(action: () => Promise<Cart>) {
    setBusy(true);
    try {
      setCart(await action());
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
      <div role="status" aria-label="Loading your cart" className="h-40 animate-pulse border border-line bg-card" />
    );
  }
  if (cart.items.length === 0) {
    return <MessagePanel title="Your cart is empty" actions={<Link href="/search" className="button-primary">Browse phones</Link>} />;
  }
  return (
    <div className="grid gap-8 lg:grid-cols-[1fr_20rem]">
      <ul className="border-t border-line">
        {cart.items.map((line) => (
          <li key={line.id} className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-3 border-b border-line bg-card p-4 sm:grid-cols-[1fr_auto_8rem] sm:items-center">
            <div>
              <Link href={`/products/${line.product.id}`} className="text-lg font-bold [font-stretch:88%] hover:text-brand hover:underline">{line.product.title}</Link>
              <p className="text-sm text-muted">{line.product.price_display} each</p>
              {line.problem && <p className="text-sm font-semibold text-alert">{line.problem}</p>}
            </div>
            <p className="text-right font-bold tabular-nums sm:order-3">{line.line_total_display}</p>
            <div className="col-span-2 flex items-center gap-3 sm:order-2 sm:col-span-1">
              <div role="group" aria-label={`Quantity of ${line.product.title}`} className="flex items-center rounded-md border border-line">
                <button type="button" aria-label="One fewer" className="size-11 text-xl disabled:opacity-40" disabled={busy || line.quantity <= 1} onClick={() => change(() => api.setQuantity(line.id, line.quantity - 1))}>−</button>
                <span className="w-8 text-center font-semibold tabular-nums">{line.quantity}</span>
                <button type="button" aria-label="One more" className="size-11 text-xl disabled:opacity-40" disabled={busy || line.quantity >= MAX_QUANTITY} onClick={() => change(() => api.setQuantity(line.id, line.quantity + 1))}>+</button>
              </div>
              <button type="button" aria-label={`Remove ${line.product.title}`} className="text-link min-h-11 px-1 text-sm" disabled={busy} onClick={() => change(() => api.removeFromCart(line.id))}>Remove</button>
            </div>
          </li>
        ))}
      </ul>
      <aside className="self-start border border-line bg-card p-5" aria-label="Summary">
        <p className="flex items-baseline justify-between"><span>Subtotal</span><span data-testid="subtotal" className="shelf-label text-2xl">{cart.subtotal_display}</span></p>
        <p className="mt-2 text-sm text-muted">Delivery and taxes are not worked out, because this shop doesn&rsquo;t take orders.</p>
        <Link href="/checkout" className="button-primary mt-5 w-full">Preview checkout</Link>
      </aside>
    </div>
  );
}
