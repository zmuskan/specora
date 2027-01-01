import { ILLUSTRATION_NOTE, isIllustrated, type Pictured } from "@/lib/pictured";

/** Shown under any list that includes a drawn phone, and nowhere else. */
export function IllustrationNote({ products, className = "mt-8" }: { products: Pictured[]; className?: string }) {
  return products.some(isIllustrated) ? <p className={`${className} text-caption text-charcoal`}>{ILLUSTRATION_NOTE}</p> : null;
}
