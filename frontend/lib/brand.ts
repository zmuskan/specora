/** "Rivet Huxley Accent Chair" by Rivet reads better as "Huxley Accent Chair" under the brand name. */
export function modelName(title: string, brand: string): string {
  const rest = title.toLowerCase().startsWith(`${brand.toLowerCase()} `) ? title.slice(brand.length + 1).trim() : title;
  return rest || title;
}
