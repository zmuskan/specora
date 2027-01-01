import Link from "next/link";

import { MessagePanel } from "@/components/common/message-panel";
import { OpenShoppie } from "@/components/assistant/open-shoppie";
import { BrandTiles } from "@/components/navigation/brand-tiles";
import { ProductCard } from "@/components/products/product-card";
import { RecentlyViewed } from "@/components/products/recently-viewed";
import { SearchBox } from "@/components/search/search-box";
import { categoryHref, EMPTY_STATE, searchHref } from "@/lib/search-state";
import { load } from "@/lib/server-api";
import type { ProductPage } from "@/types/api";

const EXAMPLES = [
  "Under ₹20,000 with 5G",
  "256GB storage and NFC",
  "Light phone with a good screen",
  "Largest battery under ₹30,000",
];

function Row({ title, note, href, page }: { title: string; note: string; href: string; page: ProductPage }) {
  if (page.items.length === 0) return null;
  return (
    <section className="page mt-14">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-x-6 gap-y-1">
        <div>
          <h2 className="text-2xl font-bold">{title}</h2>
          <p className="text-muted">{note}</p>
        </div>
        <Link href={href} className="text-link inline-flex min-h-11 items-center">See all {page.total}</Link>
      </div>
      {/* One swipeable row on phones, a grid above that. */}
      <ul className="-mx-4 flex snap-x scroll-px-4 gap-3 overflow-x-auto px-4 pb-2 sm:mx-0 sm:grid sm:grid-cols-2 sm:gap-4 sm:overflow-visible sm:p-0 lg:grid-cols-4">
        {page.items.map((product) => <li key={product.id} className="w-[17.5rem] shrink-0 snap-start sm:w-auto"><ProductCard product={product} /></li>)}
      </ul>
    </section>
  );
}

const shelf = (sort: string) => load("/products", { query: new URLSearchParams({ sort_by: sort, in_stock: "true", page_size: "4" }) });

export default async function HomePage() {
  const data = await Promise.all([
    load("/categories"), shelf("price_low"), shelf("battery_high"), shelf("weight_low"), load("/filters"),
  ]).catch(() => null);
  const inStock = { ...EMPTY_STATE, constraints: { ...EMPTY_STATE.constraints, in_stock: true } };
  return (
    <>
      <section className="border-b border-line bg-card">
        <div className="page grid gap-10 py-10 sm:py-14 lg:grid-cols-[minmax(0,7fr)_minmax(0,4fr)] lg:items-center">
          <div>
          <h1 className="text-4xl font-extrabold leading-[1.02] sm:text-6xl">
            Say what you need. See which phones qualify.
          </h1>
          <p className="mt-4 max-w-xl text-lg text-muted">
            Every must-have is checked against the listed specifications. If a value isn&rsquo;t listed, we tell you.
          </p>
          <div className="mt-7 max-w-3xl"><SearchBox /></div>
          <ul aria-label="Example searches" className="mt-4 flex flex-wrap gap-x-5 gap-y-1">
            {EXAMPLES.map((example) => (
              <li key={example}>
                <Link href={`/search?q=${encodeURIComponent(example)}`} className="text-link inline-flex min-h-9 items-center text-sm">{example}</Link>
              </li>
            ))}
          </ul>
          </div>
          {data && <BrandTiles brands={data[4].brands} total={data[4].total} />}
        </div>
      </section>

      {!data && (
        <div className="page mt-10">
          <MessagePanel title="We can't show phones right now">Please try again in a moment.</MessagePanel>
        </div>
      )}
      {data && data[1].total + data[0].length === 0 && (
        <div className="page mt-10">
          <MessagePanel title="The shelves are empty">No catalogue has been imported yet.</MessagePanel>
        </div>
      )}
      {data && data[0].length > 0 && (
        <section className="page mt-12">
          <h2 className="text-2xl font-bold">Start with a must-have</h2>
          <ul className="mt-5 grid grid-cols-2 gap-px border border-line bg-line lg:grid-cols-4">
            {data[0].map((category) => (
              <li key={category.key} className="bg-card">
                <Link href={categoryHref(category)} className="group flex h-full flex-col p-4 hover:bg-tint sm:p-5">
                  <span className="text-lg font-bold leading-tight [font-stretch:88%] group-hover:text-brand">{category.title}</span>
                  <span className="mt-0.5 text-sm text-muted">{category.description}</span>
                  <span className="mt-3 text-sm font-semibold tabular-nums">{category.count} {category.count === 1 ? "phone" : "phones"}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {data && (
        <>
          <Row title="Lowest prices" note="In stock, cheapest first." href={searchHref({ ...inStock, sort_by: "price_low" })} page={data[1]} />
          <section className="page mt-14">
            <div className="flex flex-col items-start gap-5 bg-brand p-6 text-white sm:flex-row sm:items-center sm:justify-between sm:p-9">
              <div>
                <h2 className="text-2xl font-bold sm:text-3xl">Not sure which one?</h2>
                <p className="mt-1 max-w-xl text-[#d9e9e2]">
                  Shoppie can narrow the list with you, compare two phones, or explain what a specification means.
                </p>
              </div>
              <OpenShoppie />
            </div>
          </section>
          <Row title="Largest listed batteries" note="In stock, by capacity. Capacity is not running time." href={searchHref({ ...inStock, sort_by: "battery_high" })} page={data[2]} />
          <Row title="Lightest" note="In stock, by listed weight." href={searchHref({ ...inStock, sort_by: "weight_low" })} page={data[3]} />
        </>
      )}
      <RecentlyViewed />
    </>
  );
}
