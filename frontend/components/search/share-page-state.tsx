"use client";

import { useEffect } from "react";

import { useShop } from "@/hooks/use-shop";
import type { ShoppingState } from "@/types/api";

/** Lets Shoppie see the filters on this page. */
export function SharePageState({ state }: { state: ShoppingState }) {
  const { setPageState } = useShop();
  const serialised = JSON.stringify(state);
  useEffect(() => {
    setPageState(JSON.parse(serialised) as ShoppingState);
    return () => setPageState(null);
  }, [serialised, setPageState]);
  return null;
}
