import type { Metadata } from "next";

import { CartView } from "@/components/cart/cart-view";

export const metadata: Metadata = { title: "Cart" };

export default function CartPage() {
  return (
    <div className="page pt-8 lg:pt-12">
      <h1 className="title mb-8">Your cart</h1>
      <CartView />
    </div>
  );
}
