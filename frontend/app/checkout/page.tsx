import type { Metadata } from "next";

import { CheckoutView } from "@/components/cart/checkout-view";

export const metadata: Metadata = { title: "Checkout preview" };

export default function CheckoutPage() {
  return (
    <div className="page pt-8 lg:pt-12">
      <h1 className="title mb-8">Checkout preview</h1>
      <CheckoutView />
    </div>
  );
}
