"use client";

import type { ReactNode } from "react";

import { useShop } from "@/hooks/use-shop";

/** On wide screens the page makes room for Shoppie, so the results it changes stay in view. */
export function PageFrame({ children }: { children: ReactNode }) {
  const { assistantOpen } = useShop();
  return <div className={`flex min-h-dvh flex-col ${assistantOpen ? "xl:mr-[26rem]" : ""}`}>{children}</div>;
}
