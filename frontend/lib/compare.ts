/** The comparison of these products, or the page that says how to start one. */
export const compareHref = (items: { id: string }[]) =>
  items.length > 0 ? `/compare?ids=${items.map((item) => encodeURIComponent(item.id)).join(",")}` : "/compare";
