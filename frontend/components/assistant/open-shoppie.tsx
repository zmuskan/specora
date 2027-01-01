"use client";

import type { ReactNode } from "react";

import { useShop } from "@/hooks/use-shop";

/** Opens the assistant. With a question, it is asked at once. */
export function OpenShoppie({ question, className = "button-quiet", children = "Ask Shoppie" }: { question?: string; className?: string; children?: ReactNode }) {
  const { askShoppie } = useShop();
  return <button type="button" onClick={() => askShoppie(question)} className={className}>{children}</button>;
}
