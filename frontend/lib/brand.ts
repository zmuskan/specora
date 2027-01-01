/** "Cedar Lite 5G" by Cedar reads better as "Lite 5G" under the brand name. */
export function modelName(title: string, brand: string): string {
  const rest = title.toLowerCase().startsWith(`${brand.toLowerCase()} `) ? title.slice(brand.length + 1).trim() : title;
  return rest || title;
}
