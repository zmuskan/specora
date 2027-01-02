const SIZES = { card: "text-base", row: "text-[0.9375rem]", page: "text-2xl" };

/** Rupees as the API formats them, or plainly no price. There are no struck-through or "was" prices, because there are none. */
export function Price({ value, size = "card", listed = true }: { value: string; size?: keyof typeof SIZES; listed?: boolean }) {
  return <span data-price className={listed ? `font-semibold tabular-nums ${SIZES[size]}` : `text-charcoal ${size === "page" ? "text-base" : "text-sm"}`}>{value}</span>;
}
