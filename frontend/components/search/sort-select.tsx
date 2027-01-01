"use client";

import { useRouter } from "next/navigation";
import { startTransition, useOptimistic } from "react";

import { ChevronIcon } from "@/components/common/icons";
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

export function SortSelect({ state, asked }: { state: ShoppingState; asked?: string | null }) {
  const router = useRouter();
  const [sortBy, setSortBy] = useOptimistic(state.sort_by);
  const change = (next: SortBy) =>
    startTransition(() => {
      setSortBy(next);
      router.push(searchHref({ ...state, sort_by: next }, asked), { scroll: false });
    });
  return (
    <label className="relative flex items-center gap-2 text-sm">
      <span className="whitespace-nowrap text-charcoal max-sm:sr-only">Sort by</span>
      <select
        className="min-h-11 appearance-none rounded-[2px] bg-transparent pl-1 pr-6 text-base font-medium transition-colors hover:text-forest sm:text-sm"
        value={sortBy}
        onChange={(event) => change(event.target.value as SortBy)}
      >
        {OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
      <ChevronIcon className="pointer-events-none absolute right-0 size-4" />
    </label>
  );
}
