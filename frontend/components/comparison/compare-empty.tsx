"use client";

import Link from "next/link";

import { MessagePanel } from "@/components/common/message-panel";
import { useShop } from "@/hooks/use-shop";
import { compareHref } from "@/lib/compare";

/** /compare with no products in the address: offer the ones already chosen. */
export function CompareEmpty() {
  const { compare } = useShop();
  const ready = compare.length > 1;
  return (
    <MessagePanel
      title={ready ? `${compare.length} products are ready to compare` : "Choose two or three products"}
      actions={
        ready ? (
          <Link href={compareHref(compare)} className="button-primary">Compare them</Link>
        ) : (
          <Link href="/search" className="button-primary">Browse products</Link>
        )
      }
    >
      {compare.length > 0 ? `Chosen: ${compare.map((item) => item.title).join(", ")}.` : "Press Compare on a product to add it here."}
    </MessagePanel>
  );
}
