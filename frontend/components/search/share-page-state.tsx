"use client";

import { useEffect } from "react";

import { useShop, type Shopping } from "@/hooks/use-shop";

/** Tells Shoppie what the results page is showing. */
export function SharePageState(props: Shopping) {
  const { setShopping } = useShop();
  const serialised = JSON.stringify(props);
  useEffect(() => setShopping(JSON.parse(serialised) as Shopping), [serialised, setShopping]);
  return null;
}

/** On a product page "it" means this product. The shopper's requirements stay as they were. */
export function ShareProduct({ id }: { id: string }) {
  const { lookAt } = useShop();
  useEffect(() => lookAt(id), [id, lookAt]);
  return null;
}
