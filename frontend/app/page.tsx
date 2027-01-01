import Image from "next/image";
import Link from "next/link";

import hero from "@/assets/scenes/hero.webp";
import studio from "@/assets/scenes/studio.webp";
import trio from "@/assets/scenes/trio.webp";
import { OpenShoppie } from "@/components/assistant/open-shoppie";
import { ArrowIcon } from "@/components/common/icons";
import { MessagePanel } from "@/components/common/message-panel";
import { MoreLink, SectionHeading } from "@/components/common/section-heading";
import { TryAgain } from "@/components/common/try-again";
import { ProductCard } from "@/components/products/product-card";
import { ILLUSTRATION_NOTE } from "@/components/products/product-image";
import { RecentlyViewed } from "@/components/products/recently-viewed";
import { SearchField } from "@/components/search/search-field";
import { SearchShortcuts } from "@/components/search/search-shortcuts";
import { categoryHref, EMPTY_STATE, searchHref } from "@/lib/search-state";
import { load } from "@/lib/server-api";
import type { Category, ProductCard as Product, SortBy } from "@/types/api";

const QUESTIONS = ["Find a 5G phone under ₹25,000", "I care most about battery", "What does IP68 mean?"];

/** Each shelf is ordered by one listed value. The reasons stay true when phones tie for first place. */
const SHELVES: { sort: SortBy; reason: string; title: string; note: string; spec: string }[] = [
  { sort: "weight_low", reason: "None lighter", title: "Light in the hand", note: "By listed weight", spec: "weight_g" },
  { sort: "battery_high", reason: "No larger battery", title: "Room in reserve", note: "By battery capacity, which isn’t running time", spec: "battery_mah" },
  { sort: "display_high", reason: "None faster to refresh", title: "Quick to redraw", note: "By screen refresh rate", spec: "refresh_rate" },
  { sort: "price_low", reason: "None priced lower", title: "Easy on the budget", note: "By price", spec: "price" },
];

const shelf = (sort: SortBy) => load("/products", { query: new URLSearchParams({ sort_by: sort, in_stock: "true", page_size: "8" }) });
const inStock = { ...EMPTY_STATE, constraints: { ...EMPTY_STATE.constraints, in_stock: true } };

const FEATURED = 3;

/** The first phone from each shelf, up to three. One that leads two shelves is shown once. */
function pickFeatured(shelves: Product[][]): { product: Product; reason: string }[] {
  const seen = new Set<string>();
  return shelves.flatMap((items, index) => {
    const product = items[0];
    if (!product || seen.has(product.id)) return [];
    seen.add(product.id);
    return [{ product, reason: SHELVES[index]!.reason }];
  }).slice(0, FEATURED);
}

function Hero() {
  return (
    <section className="grid lg:min-h-[min(46rem,calc(100dvh-7rem))] lg:grid-cols-2 2xl:min-h-[min(54rem,calc(100dvh-7rem))]">
      <div className="flex items-center px-5 pb-10 pt-12 sm:px-8 sm:py-16 lg:px-12 2xl:pl-[max(4rem,calc((100vw-90rem)/2+4rem))] 2xl:pr-16">
        <div className="w-full max-w-[38rem]">
          <p className="label">The smarter way to choose</p>
          <h1 className="display mt-6">
            A phone that feels right. <em className="block">A choice that makes sense.</em>
          </h1>
          <p className="mt-6 text-[1.0625rem] text-charcoal">Tell us what matters. Explore the details. Find the phone that fits.</p>
          <div className="mt-9"><SearchField id="home-search" large /></div>
          <div className="mt-2.5"><SearchShortcuts /></div>
        </div>
      </div>
      <div className="fit fit-shown relative aspect-square overflow-hidden bg-paper sm:aspect-[8/7] [--fit-arm:1.5rem] [--fit-color:var(--color-charcoal)] [--fit-rest:1.25rem] lg:aspect-auto lg:[--fit-rest:2rem]">
        <Image src={hero} alt="Illustration of two unbranded phones on stone blocks in window light" fill priority placeholder="blur" sizes="(min-width: 64rem) 50vw, 100vw" className="object-cover object-[50%_50%] lg:object-[50%_58%]" />
      </div>
    </section>
  );
}

function Discovery({ categories }: { categories: Category[] }) {
  return (
    <section className="page section grid gap-x-12 gap-y-8 lg:grid-cols-12">
      <div className="lg:col-span-4">
        <h2 className="title">Start with what matters.</h2>
        <p className="mt-3 max-w-[36ch] text-charcoal">One detail is enough to begin. Add the rest as you go.</p>
      </div>
      <ul className="grid gap-x-12 border-t border-hairline sm:grid-cols-2 lg:col-span-8">
        {categories.map((category) => (
          <li key={category.key}>
            <Link href={categoryHref(category)} className="group/row flex min-h-20 items-center gap-5 border-b border-hairline py-4 transition-colors hover:border-ink">
              <span className="min-w-0 flex-1">
                <span className="block text-[1.0625rem] font-semibold leading-snug">{category.title}</span>
                <span className="block text-sm text-charcoal">{category.description}</span>
              </span>
              <span className="text-sm tabular-nums text-charcoal">{category.count}<span className="sr-only"> phones</span></span>
              <ArrowIcon className="size-4.5 text-grey transition-[translate,color] group-hover/row:translate-x-1 group-hover/row:text-ink" />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

function ShoppieIntroduction() {
  return (
    <section className="on-dark section grid bg-studio text-white lg:grid-cols-2">
      <div className="fit fit-shown relative aspect-[5/4] overflow-hidden [--fit-arm:1.5rem] [--fit-color:rgb(255_255_255/0.45)] [--fit-rest:1.25rem] lg:order-2 lg:[--fit-rest:2rem] lg:aspect-auto lg:min-h-[38rem]">
        <Image src={studio} alt="" fill sizes="(min-width: 64rem) 50vw, 100vw" className="object-cover object-[60%_30%]" />
      </div>
      <div className="flex items-center px-5 pb-16 pt-10 sm:px-8 lg:px-12 lg:py-24 2xl:pl-[max(4rem,calc((100vw-90rem)/2+4rem))]">
        <div className="reveal w-full max-w-lg">
          <h2 className="title">Meet Shoppie, <em>your second opinion.</em></h2>
          <p className="mt-4 max-w-[46ch] text-white/75">
            Say what you need and change your mind as often as you like. Shoppie narrows the list, weighs one phone against another, and shows where each fact comes from.
          </p>
          <ul className="mt-9 border-t border-white/20">
            {QUESTIONS.map((question) => (
              <li key={question}>
                <OpenShoppie question={question} fresh className="group/ask flex min-h-14 w-full items-center justify-between gap-4 border-b border-white/20 text-left transition-colors hover:border-white">
                  {question}
                  <ArrowIcon className="size-4.5 text-white/60 transition-[translate,color] group-hover/ask:translate-x-1 group-hover/ask:text-white" />
                </OpenShoppie>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function Shelf({ items, shelf: { sort, title, note, spec } }: { items: Product[]; shelf: (typeof SHELVES)[number] }) {
  return (
    <div>
      <h3 className="font-serif text-2xl leading-tight tracking-[-0.01em]">{title}</h3>
      <p className="mt-1 text-sm text-charcoal">{note}</p>
      <ol className="mt-5 border-t border-hairline">
        {items.slice(0, 5).map((product) => (
          <li key={product.id} className="max-md:nth-[n+4]:hidden">
            <Link href={`/products/${product.id}`} className="flex min-h-13 items-center justify-between gap-4 border-b border-hairline transition-colors hover:border-ink">
              <span className="font-medium">{product.title}</span>
              <span className="whitespace-nowrap text-sm tabular-nums text-charcoal">
                {spec === "price" ? product.price_display : product.highlights.find((item) => item.key === spec)?.value}
              </span>
            </Link>
          </li>
        ))}
      </ol>
      <div className="mt-2"><MoreLink href={searchHref({ ...inStock, sort_by: sort })}>See them all</MoreLink></div>
    </div>
  );
}

export default async function HomePage() {
  const data = await Promise.all([load("/categories"), Promise.all(SHELVES.map((item) => shelf(item.sort)))]).catch(() => null);
  const shelves = data?.[1].map((page) => page.items) ?? [];
  const featured = pickFeatured(shelves);
  return (
    <>
      <Hero />
      {!data && (
        <div className="page section"><MessagePanel title="We can't show phones right now" actions={<TryAgain />}>Please try again in a moment.</MessagePanel></div>
      )}
      {data && featured.length === 0 && data[0].length === 0 && (
        <div className="page section"><MessagePanel title="The shelves are empty">No catalogue has been imported yet.</MessagePanel></div>
      )}
      {data && data[0].length > 0 && <Discovery categories={data[0]} />}
      {featured.length > 0 && (
        <section className="page section">
          <SectionHeading
            title={<>A short list, <em>each for a reason.</em></>}
            note="Chosen from phones in stock, by one listed detail each."
            more={{ href: "/search", label: "See every phone" }}
          />
          <ul className="reveal mt-9 grid grid-cols-2 gap-x-4 gap-y-12 sm:gap-x-6 lg:grid-cols-4">
            {featured.map(({ product, reason }, index) => (
              <li key={product.id} className={index === 0 && featured.length === FEATURED ? "col-span-2" : ""}>
                <ProductCard product={product} reason={reason} lead={index === 0 && featured.length === FEATURED} />
              </li>
            ))}
          </ul>
          <p className="mt-8 text-caption text-charcoal">{ILLUSTRATION_NOTE}</p>
        </section>
      )}
      {data && featured.length > 0 && (
        <>
          <ShoppieIntroduction />
          <section className="page section">
            <SectionHeading title="One detail at a time." note="Every phone in stock, put in order by a single listed value." />
            <div className="reveal mt-10 grid gap-x-12 gap-y-14 md:grid-cols-2 xl:grid-cols-4">
              {SHELVES.map((item, index) => <Shelf key={item.sort} shelf={item} items={shelves[index] ?? []} />)}
            </div>
          </section>
          <section className="page section">
            <div className="grid items-center bg-paper lg:grid-cols-12">
              <div className="fit fit-shown relative aspect-[3/2] overflow-hidden [--fit-arm:1.25rem] [--fit-rest:1.25rem] lg:order-2 lg:col-span-8">
                <Image src={trio} alt="Illustration of three unbranded phones side by side" fill sizes="(min-width: 64rem) 60vw, 100vw" className="object-cover" />
              </div>
              <div className="px-5 py-10 sm:px-8 lg:col-span-4 lg:px-10">
                <h2 className="title">Put them side by side.</h2>
                <p className="mt-3 max-w-[38ch] text-charcoal">Choose two or three phones and see only what sets them apart.</p>
                <Link href="/compare" className="button-primary mt-7">Compare phones</Link>
              </div>
            </div>
          </section>
        </>
      )}
      <RecentlyViewed />
    </>
  );
}
