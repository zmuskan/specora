import { ChevronIcon } from "@/components/common/icons";
import { Evidence } from "@/components/products/evidence";
import { ProductCard } from "@/components/products/product-card";
import type { RecommendedProduct } from "@/types/api";

export function ResultCard({ item, explain, best, eager }: { item: RecommendedProduct; explain: boolean; best?: boolean; eager?: boolean }) {
  return (
    <ProductCard product={item.product} best={best} eager={eager}>
      {explain && item.answer.claims.length > 0 && (
        <details className="group/why mt-3 border-t border-hairline text-caption">
          <summary className="flex min-h-10 items-center justify-between font-medium text-forest">
            Why it&rsquo;s here <ChevronIcon className="size-3.5 transition-transform group-open/why:rotate-180" />
          </summary>
          <ul className="space-y-1 pb-1">{item.answer.claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}</ul>
          <Evidence answer={item.answer} />
        </details>
      )}
    </ProductCard>
  );
}
