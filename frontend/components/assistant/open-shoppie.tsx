"use client";

import type { ReactNode } from "react";

import { useShop } from "@/hooks/use-shop";

/** Opens the assistant. With a question, it is asked at once. `fresh` sets earlier requirements aside. */
export function OpenShoppie({ question, fresh, className = "button-quiet", children = "Ask Shoppie" }: { question?: string; fresh?: boolean; className?: string; children?: ReactNode }) {
  const { askShoppie } = useShop();
  return <button type="button" onClick={() => askShoppie(question, fresh)} className={className}>{children}</button>;
}
