import type { FilterOptions, SortBy } from "@/types/api";

const LABELS: Record<SortBy, string> = {
  recommended: "Best match", price_low: "Price, low to high", price_high: "Price, high to low",
  battery_high: "Battery", weight_low: "Lightest", display_high: "Refresh rate",
  capacity_high: "Largest capacity", power_high: "Most powerful", width_low: "Narrowest",
};

/** Only orders the products in view can be put in. An order already in use always stays on the list. */
export function sortOptions(options: FilterOptions, now: SortBy): { value: SortBy; label: string }[] {
  const facts = new Set(options.facets.map((facet) => facet.key));
  const phones = options.ram_gb.length > 0;
  const usable: Record<SortBy, boolean> = {
    recommended: true, price_low: options.price_min !== null, price_high: options.price_min !== null,
    battery_high: phones || facts.has("battery_hours") || facts.has("battery_capacity_mah"),
    weight_low: phones || facts.has("weight_kg"), display_high: phones,
    capacity_high: facts.has("capacity_l"), power_high: facts.has("power_w"), width_low: facts.has("width_cm"),
  };
  return (Object.keys(LABELS) as SortBy[]).filter((value) => usable[value] || value === now).map((value) => ({ value, label: LABELS[value] }));
}
