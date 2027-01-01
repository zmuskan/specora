"use client";

import { useRouter } from "next/navigation";
import { startTransition, useOptimistic } from "react";

import { searchHref } from "@/lib/search-state";
import type { ShoppingState, SortBy } from "@/types/api";

const OPTIONS: { value: SortBy; label: string }[] = [
  { value: "recommended", label: "Best match" },
  { value: "price_low", label: "Price, low to high" },
  { value: "price_high", label: "Price, high to low" },
  { value: "battery_high", label: "Battery capacity" },
  { value: "weight_low", label: "Lightest" },
  { value: "display_high", label: "Refresh rate" },
];

export function SortSelect({ state }: { state: ShoppingState }) {
  const router = useRouter();
  const [sortBy, setSortBy] = useOptimistic(state.sort_by);
  const change = (next: SortBy) =>
    startTransition(() => {
      setSortBy(next);
      router.push(searchHref({ ...state, sort_by: next }));
    });
  return (
    <label className="flex items-center gap-2 text-sm">
      <span className="whitespace-nowrap text-muted">Sort by</span>
      <select
        className="field w-auto font-semibold"
        value={sortBy}
        onChange={(event) => change(event.target.value as SortBy)}
      >
        {OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </label>
  );
}
