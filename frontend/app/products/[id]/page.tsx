import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { cache } from "react";

import { OpenShoppie } from "@/components/assistant/open-shoppie";
import { SectionHeading } from "@/components/common/section-heading";
import { Gallery } from "@/components/products/gallery";
import { Price } from "@/components/products/price";
import { AddToCart, CompareToggle, InCart } from "@/components/products/product-actions";
import { ProductCard } from "@/components/products/product-card";
import { Versions } from "@/components/products/versions";
import { RememberView } from "@/components/products/recently-viewed";
import { SpecRow } from "@/components/products/spec-row";
import { FromTheListing, Source, Specifications, WhyThisOne } from "@/components/products/specifications";
import { Stock } from "@/components/products/stock";
import { BackToResults } from "@/components/search/back-to-results";
import { ShareProduct } from "@/components/search/share-page-state";
import { ApiError } from "@/lib/api";
import { modelName } from "@/lib/brand";
import { brandHref, categoryHref, kindHref } from "@/lib/search-state";
import { load } from "@/lib/server-api";

type Props = { params: Promise<{ id: string }> };

const getProduct = cache(async (id: string) => {
  try {
    return await load("/products/{id}", { path: `/products/${encodeURIComponent(id)}` });
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) notFound();
    throw error;
  }
});

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await getProduct((await params).id)).title };
}

/** The sample catalogue's feature list, as one sentence. */
function featureLine(description: string | null | undefined): string | null {
  const parts = description?.split(/\s*;\s*/).filter(Boolean) ?? [];
  if (parts.length === 0) return null;
  const last = parts.length > 1 ? ` and ${parts.at(-1)}` : "";
  const text = (parts.length > 1 ? parts.slice(0, -1) : parts).join(", ") + last;
  return `${text.charAt(0).toUpperCase()}${text.slice(1).replace(/\.$/, "")}.`;
}

/** Long catalogue names are set smaller, so the picture and the facts stay in view. */
const nameSize = (name: string) =>
  name.length > 70 ? "text-[clamp(1.5rem,1.3rem+0.8vw,2rem)] leading-[1.14]"
    : name.length > 34 ? "text-[clamp(1.75rem,1.4rem+1.3vw,2.5rem)] leading-[1.1]"
    : "text-[clamp(2.5rem,1.9rem+2vw,3.75rem)] leading-[1.03]";

export default async function ProductPage({ params }: Props) {
  const product = await getProduct((await params).id);
  const phone = product.category === "phones";
  const features = phone ? featureLine(product.description) : null;
  const name = modelName(product.title, product.brand);
  return (
    <div className="page pt-4 lg:pt-6">
      <RememberView id={product.id} title={product.title} brand={product.brand} category={product.category} image_url={product.image_url} />
      <ShareProduct id={product.id} />
      <nav aria-label="Breadcrumb" className="text-caption text-charcoal">
        <Link href={categoryHref({ key: product.category })} className="inline-flex min-h-9 items-center transition-colors hover:text-ink">{product.category_label}</Link>
        <span aria-hidden="true" className="px-2 text-grey">/</span>
        <Link href={brandHref(product.brand)} className="inline-flex min-h-9 items-center transition-colors hover:text-ink">{product.brand}</Link>
        <BackToResults />
      </nav>

      <div className="mt-2 grid gap-x-12 gap-y-9 lg:grid-cols-12 xl:gap-x-20">
        <div className="lg:col-span-7"><Gallery product={product} /></div>
        <div className="lg:sticky lg:top-28 lg:col-span-5 lg:self-start lg:pt-4">
          <h1 aria-label={product.title}>
            <span className="block text-charcoal">{product.brand}</span>
            <span className={`mt-1 block font-serif tracking-[-0.02em] ${nameSize(name)}`}>{name}</span>
          </h1>
          <div className="mt-5 flex items-baseline gap-5">
            <Price value={product.price_display} size="page" listed={product.price !== null} />
            {(phone || product.availability !== "unknown") && <Stock availability={product.availability} />}
          </div>
          {features && <p className="mt-5 max-w-[46ch] text-charcoal">{features}</p>}
          <div className="mt-7 grid gap-2.5 xs:grid-cols-2">
            <AddToCart product={product} primary />
            <CompareToggle product={product} primary />
          </div>
          <InCart id={product.id} />
          <p className="mt-3 text-caption text-charcoal">{product.source_info.licence ? "A record from a 2021 research catalogue, not a current offer. Nothing can be bought." : "This is a demonstration. Nothing can be bought."}</p>
          <Versions product={product} />
          {product.highlights.length > 0 && (
            <>
              <h2 className="label mt-10">At a glance</h2>
              <dl className="mt-2 text-sm">
                {product.highlights.map((spec) => <SpecRow key={spec.key} label={spec.label} value={spec.value} listed={spec.listed} />)}
              </dl>
            </>
          )}
          <OpenShoppie question="Tell me about this" className="text-link mt-5 inline-flex min-h-11 items-center text-sm">Ask Shoppie about this</OpenShoppie>
        </div>
      </div>

      <WhyThisOne product={product} />
      <FromTheListing product={product} />
      <Specifications product={product} />

      {product.related.length > 0 && (
        <section className={`section ${product.related.length < 3 ? "grid gap-x-6 lg:grid-cols-2" : ""}`}>
          {product.price !== null
            ? <SectionHeading title="At a similar price" note={`In stock, within 20% of ${product.price_display}, with the same 5G support.`} />
            : <SectionHeading title="Close to this one" note="The same kind of product, with the most similar descriptions." more={product.kind ? { href: kindHref(product.kind), label: "See them all" } : undefined} />}
          <ul className={`grid grid-cols-2 gap-x-4 gap-y-12 sm:gap-x-6 ${product.related.length < 3 ? "max-lg:mt-9" : "mt-9 lg:grid-cols-4"}`}>
            {product.related.map((item) => <li key={item.id}><ProductCard product={item} /></li>)}
          </ul>
        </section>
      )}
      <Source product={product} />
    </div>
  );
}
