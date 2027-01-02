"use client";

import { useShop } from "@/hooks/use-shop";

export function Notice() {
  const { notice } = useShop();
  return (
    <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-0 top-28 z-50 flex justify-center px-5">
      {notice && <p key={notice} className="drop-in rounded-[2px] bg-ink px-4 py-2.5 text-sm text-white">{notice}</p>}
    </div>
  );
}
