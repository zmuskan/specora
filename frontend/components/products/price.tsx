const SIZES = { card: "text-base", row: "text-[0.9375rem]", page: "text-2xl" };

/** Rupees as the API formats them. There are no struck-through or "was" prices, because there are none. */
export function Price({ value, size = "card" }: { value: string; size?: keyof typeof SIZES }) {
  return <span data-price className={`font-semibold tabular-nums ${SIZES[size]}`}>{value}</span>;
}
