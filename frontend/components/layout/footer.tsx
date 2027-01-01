import Link from "next/link";

import type { CatalogueInfo } from "@/types/api";

import { Wordmark } from "./wordmark";

const LINKS = [{ href: "/", label: "Home" }, { href: "/search", label: "All phones" }, { href: "/compare", label: "Compare" }, { href: "/cart", label: "Cart" }];

export function Footer({ catalogue }: { catalogue: CatalogueInfo | null }) {
  return (
    <footer className="mt-24 border-t border-hairline pb-20 sm:mt-32">
      <div className="page grid gap-x-12 gap-y-10 pt-12 lg:grid-cols-12">
        <div className="lg:col-span-4"><Wordmark /></div>
        <div className="space-y-3 text-sm text-charcoal lg:col-span-6">
          <p className="text-ink">Specora is a demonstration shop.</p>
          <p className="max-w-[62ch]">
            {catalogue?.is_demonstration && "These are sample phones, not real products. "}
            Prices, stock and specifications come from {catalogue?.products ? `a catalogue of ${catalogue.products} phones` : "one catalogue file"},
            not from live sellers. Nothing can be bought here and no payment is taken.
          </p>
          <p className="max-w-[62ch]">“Not listed” means the catalogue has no value. It doesn&rsquo;t mean the phone lacks the feature.</p>
        </div>
        <nav aria-label="Footer" className="flex flex-col lg:col-span-2 lg:items-end">
          {LINKS.map((link) => <Link key={link.href} href={link.href} className="inline-flex min-h-9 items-center text-sm transition-colors hover:text-forest">{link.label}</Link>)}
        </nav>
      </div>
    </footer>
  );
}
