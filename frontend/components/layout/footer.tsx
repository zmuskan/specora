import Link from "next/link";

import type { CatalogueInfo } from "@/types/api";

import { Wordmark } from "./wordmark";

const LINKS = [{ href: "/", label: "Home" }, { href: "/search", label: "Everything" }, { href: "/compare", label: "Compare" }, { href: "/cart", label: "Cart" }];

/** Names the dataset, its makers and its licence wherever its products can appear. */
export function Footer({ catalogue }: { catalogue: CatalogueInfo | null }) {
  const source = catalogue?.source_info;
  const priced = catalogue?.has_prices ?? true;
  return (
    <footer className="mt-24 border-t border-hairline pb-20 sm:mt-32">
      <div className="page grid gap-x-12 gap-y-10 pt-12 lg:grid-cols-12">
        <div className="lg:col-span-4"><Wordmark /></div>
        <div className="space-y-3 text-sm text-charcoal lg:col-span-6">
          <p className="text-ink">Specora is a demonstration shop. Nothing can be bought here and no payment is taken.</p>
          {catalogue?.is_demonstration ? (
            <p className="max-w-[62ch]">These are sample phones, not real products. Prices, stock and specifications come from a catalogue of {catalogue.products} phones, not from live sellers.</p>
          ) : (
            <p className="max-w-[62ch]">
              {catalogue?.products ? `The ${(catalogue.products - catalogue.samples).toLocaleString("en-IN")} ${catalogue.samples ? "products that are not sample phones" : "products"} are` : "Products are"} real records from a historical research catalogue, not current offers.
              {Boolean(catalogue?.samples) && ` The ${catalogue!.samples} sample phones are made up, with their prices and stock.`}
              {!priced && " It lists no prices and no stock, so none are shown."}
            </p>
          )}
          <p className="max-w-[62ch]">“Not listed” means the catalogue has no value. It doesn&rsquo;t mean the product lacks the feature.</p>
          {source?.licence && source.licence_url && source.url && (
            <div className="max-w-[62ch] space-y-3 border-t border-hairline pt-3 text-caption">
              <p>{source.credit}</p>
              <p>
                <a href={source.url} className="text-link" rel="noreferrer">{source.name}</a>, used under{" "}
                <a href={source.licence_url} className="text-link" rel="license noreferrer">{source.licence}</a>. {source.changes}
              </p>
            </div>
          )}
        </div>
        <nav aria-label="Footer" className="flex flex-col lg:col-span-2 lg:items-end">
          {LINKS.map((link) => <Link key={link.href} href={link.href} className="inline-flex min-h-9 items-center text-sm transition-colors hover:text-forest">{link.label}</Link>)}
        </nav>
      </div>
    </footer>
  );
}
