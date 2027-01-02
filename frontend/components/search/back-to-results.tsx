"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";

import { useShop } from "@/hooks/use-shop";
import { searchHref } from "@/lib/search-state";

const never = () => () => {};

/** The last search in this tab, as an address. Null on the server and before any search. */
export function useLastSearch(): string | null {
  const { shopping } = useShop();
  const inBrowser = useSyncExternalStore(never, () => true, () => false);
  return inBrowser && shopping && shopping.labels.length > 0 ? searchHref(shopping.state, shopping.asked) : null;
}

export function BackToResults() {
  const href = useLastSearch();
  if (!href) return null;
  return <Link href={href} className="text-link float-right inline-flex min-h-9 items-center">Back to your results</Link>;
}
