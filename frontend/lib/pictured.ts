export type Pictured = { id: string; title: string; category?: string; image_url?: string | null };

/** Only a sample phone is ever drawn. Anything else without a picture says so. */
export const isIllustrated = (product: Pictured) => !product.image_url && (product.category ?? "phones") === "phones";

export const ILLUSTRATION_NOTE = "Pictures of the sample phones are illustrations, not photographs.";
