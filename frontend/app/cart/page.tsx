import type { Metadata } from "next";

import { CartView } from "@/components/cart/cart-view";

export const metadata: Metadata = { title: "Cart" };

export default function CartPage() {
  return (
    <div className="page py-8">
      <h1 className="mb-6 text-3xl font-bold">Your cart</h1>
      <CartView />
    </div>
  );
}
