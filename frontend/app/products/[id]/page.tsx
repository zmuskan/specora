import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { cache } from "react";

import { ProductActions } from "@/components/products/product-actions";
import { ProductCard } from "@/components/products/product-card";
import { ProductImage } from "@/components/products/product-image";
import { Stock } from "@/components/products/stock";
import { ApiError } from "@/lib/api";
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

export default async function ProductPage({ params }: Props) {
  const product = await getProduct((await params).id);
  const features = product.description?.split(/\s*;\s*/).filter(Boolean) ?? [];
  const lead = product.highlights.filter((spec) => ["ram_gb", "storage_gb", "battery_mah", "weight_g"].includes(spec.key));
  return (
    <div className="page py-8">
      <nav aria-label="Breadcrumb" className="text-sm text-muted">
        <Link href="/search" className="inline-flex min-h-9 items-center hover:text-brand">All phones</Link>
        <span aria-hidden="true"> / </span>
        <Link href={`/search?interpret=false&brands_include=${encodeURIComponent(product.brand)}`} className="inline-flex min-h-9 items-center hover:text-brand">{product.brand}</Link>
      </nav>

      <div className="mt-4 grid gap-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
        <section className="lg:sticky lg:top-24 lg:self-start">
          <ProductImage src={product.image_url} alt={product.title} className="mb-6 max-h-96 border border-line" />
          <h1 className="text-4xl font-extrabold leading-none sm:text-5xl">{product.title}</h1>
          <div className="mt-5 flex flex-wrap items-center gap-4">
            <span className="shelf-label text-3xl">{product.price_display}</span>
            <Stock availability={product.availability} />
          </div>
          <dl className="mt-6 grid grid-cols-2 gap-px border border-line bg-line sm:grid-cols-4">
            {lead.map((spec) => (
              <div key={spec.key} className="bg-card p-3">
                <dt className="text-xs text-muted">{spec.label}</dt>
                <dd className={spec.listed ? "text-lg font-bold tabular-nums [font-stretch:86%]" : "text-muted"}>{spec.value}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-6"><ProductActions product={product} large /></div>
          {features.length > 0 && (
            <div className="mt-8">
              <h2 className="text-lg font-bold">Key features</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 marker:text-brand">
                {features.map((feature) => <li key={feature}>{feature.charAt(0).toUpperCase() + feature.slice(1)}</li>)}
              </ul>
            </div>
          )}
        </section>

        <section>
          <h2 className="text-2xl font-bold">Specifications</h2>
          <table className="mt-3 w-full border-collapse bg-card text-left">
            <tbody>
              {[...product.specifications, ...Object.entries(product.other_attributes).map(([label, value]) => ({ key: label, label, value, listed: true }))].map((spec) => (
                <tr key={spec.key} className="border-b border-line">
                  <th scope="row" className="w-1/2 px-3 py-2.5 font-normal text-muted sm:px-4">{spec.label}</th>
                  <td className={`px-3 py-2.5 sm:px-4 ${spec.listed ? "font-semibold tabular-nums" : "text-muted"}`}>{spec.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-3 text-sm text-muted">
            From catalogue record {product.source_record} ({product.source}). “Not listed” means the record has no value.
            Megapixels don&rsquo;t show photo quality, and battery capacity isn&rsquo;t running time.
          </p>
        </section>
      </div>

      {product.related.length > 0 && (
        <section className="mt-16">
          <h2 className="text-2xl font-bold">At a similar price</h2>
          <p className="text-muted">In stock, within 20% of {product.price_display}, with the same 5G support.</p>
          <ul className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {product.related.map((item) => <li key={item.id}><ProductCard product={item} /></li>)}
          </ul>
        </section>
      )}
    </div>
  );
}
