import { Evidence } from "@/components/products/evidence";
import { ProductCard } from "@/components/products/product-card";
import type { RecommendedProduct } from "@/types/api";

export function ResultCard({ item, explain }: { item: RecommendedProduct; explain: boolean }) {
  return (
    <ProductCard product={item.product}>
      {explain && (
        <div className="mt-4 bg-tint px-3 py-2.5 text-sm">
          <h4 className="font-bold">Why it&rsquo;s here</h4>
          <ul className="mt-1 space-y-1">
            {item.answer.claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}
          </ul>
          <Evidence answer={item.answer} />
        </div>
      )}
    </ProductCard>
  );
}
