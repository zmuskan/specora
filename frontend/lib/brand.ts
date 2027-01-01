/** Quiet tones that tell brands apart. All keep dark text readable. */
const TONES = ["#d3e2d8", "#ecdcc4", "#d0dde8", "#edd5cb", "#e3e2bb", "#d6dbd7", "#c9dfe0", "#e9dfd6"];

/** A short safe name for a brand, for use as an attribute value and in CSS. */
export function brandKey(brand: string): string {
  let sum = 7;
  for (const letter of brand.toLowerCase()) sum = (sum * 31 + letter.codePointAt(0)!) >>> 0;
  return `b${sum.toString(36)}`;
}

/** Neighbouring brands get different tones, and each brand keeps its tone on every page. */
export function brandStyles(brands: string[]): string {
  return brands.map((brand, index) => `[data-brand="${brandKey(brand)}"]{background-color:${TONES[index % TONES.length]}}`).join("");
}

/** "Cedar Lite 5G" by Cedar reads better as "Lite 5G" under the brand name. */
export function modelName(title: string, brand: string): string {
  const rest = title.toLowerCase().startsWith(`${brand.toLowerCase()} `) ? title.slice(brand.length + 1).trim() : title;
  return rest || title;
}
