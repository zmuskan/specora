"use client";

import { useShop } from "@/hooks/use-shop";

export function Notice() {
  const { notice } = useShop();
  return (
    <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-0 top-20 z-50 flex justify-center px-4">
      {notice && <p className="rounded-md bg-ink px-4 py-3 text-sm font-medium text-white shadow-lg">{notice}</p>}
    </div>
  );
}
