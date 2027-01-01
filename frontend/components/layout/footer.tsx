import Link from "next/link";

import type { CatalogueInfo } from "@/types/api";

export function Footer({ catalogue }: { catalogue: CatalogueInfo | null }) {
  return (
    <footer className="mt-16 border-t border-line bg-card pb-24 sm:pb-20">
      <div className="page grid gap-6 py-10 text-sm text-muted sm:grid-cols-[2fr_1fr]">
        <div className="max-w-prose space-y-2">
          <p className="font-semibold text-ink">Specora is a demonstration shop.</p>
          <p>
            Prices, stock and specifications come from {catalogue?.products ? `a catalogue of ${catalogue.products} phones` : "one catalogue file"},
            not from live sellers. Nothing here can be bought, and no payment is taken.
          </p>
          <p>“Not listed” means the catalogue has no value. It does not mean the phone lacks the feature.</p>
        </div>
        <nav aria-label="Footer" className="flex flex-col gap-1 sm:items-end">
          <Link className="inline-flex min-h-8 items-center hover:text-brand" href="/search">All phones</Link>
          <Link className="inline-flex min-h-8 items-center hover:text-brand" href="/compare">Compare</Link>
          <Link className="inline-flex min-h-8 items-center hover:text-brand" href="/cart">Cart</Link>
        </nav>
      </div>
    </footer>
  );
}
