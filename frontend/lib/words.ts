import type { FilterStep } from "@/types/api";

/** "74 headphones" when the results are all one kind of thing, otherwise "74 products". */
export function countOf(total: number, filters: FilterStep[] = []): string {
  const kind = filters.find((step) => step.key === "kinds")?.label;
  const noun = total !== 1 && kind && !kind.includes(",") ? lowered(kind) : total === 1 ? "product" : "products";
  return `${total.toLocaleString("en-IN")} ${noun}`;
}

/** "Desks" to "desks", but "TVs" and "USB hubs" keep their capitals. */
export const lowered = (text: string) => (/^[A-Z][a-z]/.test(text) ? text.charAt(0).toLowerCase() + text.slice(1) : text);
