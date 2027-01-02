import type { ProductCard } from "@/types/api";

const TEXT = { in_stock: "In stock", out_of_stock: "Out of stock", unknown: "Stock not listed" };

export function Stock({ availability }: { availability: ProductCard["availability"] }) {
  const tone = availability === "in_stock" ? "text-forest" : availability === "out_of_stock" ? "text-alert" : "text-charcoal";
  return <span className={`text-caption font-medium ${tone}`}>{TEXT[availability]}</span>;
}
