import type { Metadata } from "next";

import { CheckoutView } from "@/components/cart/checkout-view";

export const metadata: Metadata = { title: "Checkout preview" };

export default function CheckoutPage() {
  return (
    <div className="page py-8">
      <h1 className="mb-6 text-3xl font-bold">Checkout preview</h1>
      <CheckoutView />
    </div>
  );
}
