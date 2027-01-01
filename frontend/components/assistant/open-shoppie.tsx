"use client";

import { useShop } from "@/hooks/use-shop";

export function OpenShoppie() {
  const { setAssistantOpen } = useShop();
  return (
    <button type="button" onClick={() => setAssistantOpen(true)} className="min-h-12 shrink-0 rounded-md bg-label px-6 font-bold text-ink hover:bg-white">
      Ask Shoppie
    </button>
  );
}
