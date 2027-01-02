import type { Category, Constraints, FilterStep, ShoppingState } from "@/types/api";

export type ConstraintKey = keyof Constraints;

export const EMPTY_STATE: ShoppingState = {
  constraints: {
    max_price: null, min_price: null, min_ram_gb: null, min_storage_gb: null, min_battery_mah: null,
    min_refresh_rate: null, min_main_camera_mp: null, max_weight_g: null, supports_5g: null,
    supports_nfc: null, wireless_charging: null, dual_sim: null, water_resistance: null,
    in_stock: null, brands_include: [], brands_exclude: [], categories: [], kinds: [], attributes: {},
  },
  preferences: [],
  sort_by: "recommended",
  search_text: "",
  kind_words: "",
  last_results: [],
};

export const PREFERENCE_LABELS: Record<ShoppingState["preferences"][number], string> = {
  battery: "Battery", camera: "Camera", performance: "Performance", display: "Display",
  lightweight: "Light weight", compact: "Small size",
};

/**
 * The exact state as a URL. `interpret=false` tells the API to use these values as they are, so a
 * removed filter does not come back from the original sentence.
 */
export function stateToParams(state: ShoppingState): URLSearchParams {
  const params = new URLSearchParams();
  if (state.search_text) params.set("q", state.search_text);
  params.set("interpret", "false");
  for (const [key, value] of Object.entries(state.constraints)) {
    if (Array.isArray(value)) value.forEach((item) => params.append(key, item));
    else if (value !== null && typeof value === "object") Object.entries(value).forEach(([name, text]) => params.append(key, `${name}:${text}`));
    else if (value !== null && value !== undefined) params.set(key, String(value));
  }
  state.preferences.forEach((item) => params.append("preferences", item));
  if (state.kind_words && state.constraints.kinds.length > 0) params.set("kind_words", state.kind_words);
  if (state.sort_by !== "recommended") params.set("sort_by", state.sort_by);
  return params;
}

/** `asked` is the shopper's own sentence. It is only shown, so later changes to the filters can keep it. */
export function searchHref(state: ShoppingState, asked?: string | null): string {
  const params = stateToParams(state);
  if (asked) params.set("asked", asked);
  return `/search?${params}`;
}

/** Same for two states that ask for the same products in the same order. */
export const stateKey = (state: ShoppingState) => stateToParams(state).toString();

export function withConstraint<K extends ConstraintKey>(
  state: ShoppingState, key: K, value: Constraints[K],
): ShoppingState {
  return { ...state, constraints: { ...state.constraints, [key]: value } };
}

export const brandHref = (name: string) => searchHref(withConstraint(EMPTY_STATE, "brands_include", [name]));

export const categoryHref = ({ key }: Pick<Category, "key">) => searchHref(withConstraint(EMPTY_STATE, "categories", [key]));

export const kindHref = (key: string) => searchHref(withConstraint(EMPTY_STATE, "kinds", [key]));

/** One fact a category lists, such as "power_w" with ">=1500" or "colour" with "Black|White". Null clears it. */
export function withAttribute(state: ShoppingState, key: string, value: string | null): ShoppingState {
  const others = { ...state.constraints.attributes };
  delete others[key];
  return withConstraint(state, "attributes", value ? { ...others, [key]: value } : others);
}

/** Without one requirement, named as the API names it: a field of its own or a category's attribute. */
export const withoutRequirement = (state: ShoppingState, key: string) =>
  key in EMPTY_STATE.constraints
    ? withConstraint(state, key as ConstraintKey, EMPTY_STATE.constraints[key as ConstraintKey])
    : withAttribute(state, key, null);

export type Chip = { id: string; label: string; href: string };

/** One removable chip per thing that is narrowing or ordering the results. */
export function activeChips(state: ShoppingState, filters: FilterStep[], asked?: string | null): Chip[] {
  const chips: Chip[] = filters.map((filter) => ({
    id: filter.key,
    label: filter.label,
    href: searchHref(withoutRequirement(state, filter.key), asked),
  }));
  for (const preference of state.preferences) {
    chips.push({
      id: `preference-${preference}`,
      label: `Prefers: ${PREFERENCE_LABELS[preference]}`,
      href: searchHref({ ...state, preferences: state.preferences.filter((p) => p !== preference) }, asked),
    });
  }
  if (state.search_text) {
    chips.push({
      id: "search-text",
      label: `“${state.search_text}”`,
      href: searchHref({ ...state, search_text: "" }, asked),
    });
  }
  return chips;
}

/** Keep only parameters the API accepts. Anything else in a hand-edited URL is ignored. */
export function readSearchParams(raw: Record<string, string | string[] | undefined>): URLSearchParams {
  const allowed = new Set([
    "q", "interpret", "page", "sort_by", "preferences", "kind_words", ...Object.keys(EMPTY_STATE.constraints),
  ]);
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(raw)) {
    if (!allowed.has(key) || value === undefined) continue;
    for (const item of Array.isArray(value) ? value : [value]) if (item !== "") params.append(key, item);
  }
  return params;
}
