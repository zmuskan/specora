import Image from "next/image";
import Link from "next/link";

import studio from "@/assets/scenes/studio.webp";
import trio from "@/assets/scenes/trio.webp";
import { OpenShoppie } from "@/components/assistant/open-shoppie";
import { ArrowIcon } from "@/components/common/icons";
import { MessagePanel } from "@/components/common/message-panel";
import { MoreLink, SectionHeading } from "@/components/common/section-heading";
import { TryAgain } from "@/components/common/try-again";
import { Hero } from "@/components/home/hero";
import { ProductCard } from "@/components/products/product-card";
import { IllustrationNote } from "@/components/products/illustration-note";
import { ProductImage } from "@/components/products/product-image";
import { RecentlyViewed } from "@/components/products/recently-viewed";
import { modelName } from "@/lib/brand";
import { categoryHref, EMPTY_STATE, searchHref, stateToParams, withConstraint } from "@/lib/search-state";
import { load } from "@/lib/server-api";
import { lowered } from "@/lib/words";
import type { Category, ProductCard as Product, SortBy } from "@/types/api";

const QUESTIONS = ["Find a coffee machine for a small kitchen", "Show me Bluetooth speakers", "What does thread count mean?"];

/** Each shelf is one kind of thing, ordered by one listed value. The reasons stay true when products tie for first place. */
const SHELVES: { kind: string; sort: SortBy; reason: string; title: string; note: string; spec: string }[] = [
  { kind: "headphones", sort: "weight_low", reason: "No headphones lighter", title: "Light on the ears", note: "Headphones, by listed weight", spec: "weight_kg" },
  { kind: "kettle", sort: "capacity_high", reason: "No kettle holds more", title: "Enough for everyone", note: "Kettles, by capacity", spec: "capacity_l" },
  { kind: "speaker", sort: "power_high", reason: "No speaker rated higher", title: "Room to fill", note: "Speakers, by rated power, which isn’t loudness", spec: "power_w" },
  { kind: "desk", sort: "width_low", reason: "No desk narrower", title: "For the small room", note: "Desks, by width", spec: "width_cm" },
];
const shelfState = ({ kind, sort }: (typeof SHELVES)[number]) => ({ ...withConstraint(EMPTY_STATE, "kinds", [kind]), sort_by: sort });
const shelf = async (item: (typeof SHELVES)[number]) => {
  const query = stateToParams(shelfState(item));
  query.set("page_size", "5");
  return (await load("/search", { query })).items.map(({ product }) => product).filter((product) => listed(product, item.spec));
};
const listed = (product: Product, key: string) => product.highlights.find((item) => item.key === key && item.listed)?.value;

/** The departments shown with a picture. The rest are one step away in the menu. */
const DEPARTMENTS = ["seating", "lighting", "headphones", "kitchen-appliances", "storage", "speakers", "rugs", "luggage"];

const FEATURED = 3;

/** The first product from each shelf, up to three. */
function pickFeatured(shelves: Product[][]): { product: Product; reason: string }[] {
  return shelves.flatMap((items, index) => (items[0] ? [{ product: items[0], reason: SHELVES[index]!.reason }] : [])).slice(0, FEATURED);
}

function Departments({ categories }: { categories: Category[] }) {
  const chosen = DEPARTMENTS.flatMap((key) => categories.filter((item) => item.key === key));
  const shown = chosen.length > 3 ? chosen : categories.slice(0, DEPARTMENTS.length);
  const rest = categories.filter((item) => !shown.includes(item));
  return (
    <section className="page section">
      <SectionHeading title="Start with what matters." note="Pick a department, or say what you need in the search above." more={{ href: "/search", label: "See everything" }} />
      <ul className="reveal mt-9 grid grid-cols-2 gap-x-4 gap-y-9 sm:gap-x-6 lg:grid-cols-4">
        {shown.map((category) => (
          <li key={category.key}>
            <Link href={categoryHref(category)} className="group/door block">
              <span className="fit block aspect-[5/4] overflow-hidden bg-paper transition-colors duration-500 group-hover/door:bg-moss group-hover/door:after:opacity-100">
                <ProductImage product={{ id: category.key, title: category.label, category: category.key, image_url: category.image_url }} sizes="(min-width: 64rem) 22rem, 50vw" decorative className="transition-transform duration-700 ease-settle motion-safe:group-hover/door:-translate-y-1" />
              </span>
              <span className="mt-3 flex items-baseline justify-between gap-3">
                <span className="text-base font-semibold leading-snug tracking-[-0.01em]">{category.label}</span>
                <span className="text-sm tabular-nums text-charcoal">{category.count.toLocaleString("en-IN")}<span className="sr-only"> products</span></span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {rest.length > 0 && (
        <p className="mt-9 max-w-[95ch] border-t border-hairline pt-5 leading-loose text-charcoal">
          <span className="pr-1">Also:</span>
          {rest.map((category, index) => <span key={category.key}>{index > 0 && ", "}<Link href={categoryHref(category)} className="underline decoration-hairline underline-offset-4 transition-colors hover:text-ink hover:decoration-ink">{lowered(category.label)}</Link></span>)}
        </p>
      )}
    </section>
  );
}

function ShoppieIntroduction() {
  return (
    <section className="on-dark section grid bg-studio text-white lg:grid-cols-2">
      <div className="fit fit-shown relative aspect-[5/4] overflow-hidden [--fit-arm:1.5rem] [--fit-color:rgb(255_255_255/0.45)] [--fit-rest:1.25rem] lg:order-2 lg:[--fit-rest:2rem] lg:aspect-auto lg:min-h-[38rem]">
        <Image src={studio} alt="" fill sizes="(min-width: 64rem) 50vw, 100vw" className="object-cover object-[50%_48%]" />
      </div>
      <div className="flex items-center px-5 pb-16 pt-10 sm:px-8 lg:px-12 lg:py-24 2xl:pl-[max(4rem,calc((100vw-90rem)/2+4rem))]">
        <div className="reveal w-full max-w-lg">
          <h2 className="title">Meet Shoppie, <em>your second opinion.</em></h2>
          <p className="mt-4 max-w-[46ch] text-white/75">
            Say what you need and change your mind as often as you like. Shoppie narrows the list, weighs one thing against another, and shows where each fact comes from.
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

function Shelf({ items, shelf: item }: { items: Product[]; shelf: (typeof SHELVES)[number] }) {
  return (
    <div>
      <h3 className="font-serif text-2xl leading-tight tracking-[-0.01em]">{item.title}</h3>
      <p className="mt-1 text-sm text-charcoal">{item.note}</p>
      <ol className="mt-5 border-t border-hairline">
        {items.map((product) => (
          <li key={product.id} className="max-md:nth-[n+4]:hidden">
            <Link href={`/products/${product.id}`} aria-label={product.title} className="flex min-h-16 items-center gap-3.5 border-b border-hairline py-2 transition-colors hover:border-ink">
              <span className="size-12 shrink-0 bg-paper"><ProductImage product={product} sizes="3rem" decorative /></span>
              <span className="line-clamp-2 min-w-0 flex-1 text-sm font-medium leading-snug">{modelName(product.title, product.brand)}</span>
              <span className="whitespace-nowrap text-sm tabular-nums text-charcoal">{listed(product, item.spec)}</span>
            </Link>
          </li>
        ))}
      </ol>
      <div className="mt-2"><MoreLink href={searchHref(shelfState(item))}>See them all</MoreLink></div>
    </div>
  );
}

export default async function HomePage() {
  const data = await Promise.all([load("/categories"), Promise.all(SHELVES.map(shelf))]).catch(() => null);
  const categories = data?.[0] ?? [];
  const shelves = data?.[1] ?? [];
  const featured = pickFeatured(shelves);
  const lead = featured.length === FEATURED;
  return (
    <>
      <Hero />
      {!data && (
        <div className="page section"><MessagePanel title="We can't show products right now" actions={<TryAgain />}>Please try again in a moment.</MessagePanel></div>
      )}
      {data && categories.length === 0 && (
        <div className="page section"><MessagePanel title="The shelves are empty">No catalogue has been imported yet.</MessagePanel></div>
      )}
      {categories.length > 0 && <Departments categories={categories} />}
      {featured.length > 0 && (
        <section className="page section">
          <SectionHeading title={<>A short list, <em>each for a reason.</em></>} note="Each leads its kind in this catalogue on one listed detail." />
          <ul className="reveal mt-9 grid grid-cols-2 gap-x-4 gap-y-12 sm:gap-x-6 lg:grid-cols-4">
            {featured.map(({ product, reason }, index) => (
              <li key={product.id} className={index === 0 && lead ? "col-span-2" : ""}>
                <ProductCard product={product} reason={reason} lead={index === 0 && lead} />
              </li>
            ))}
          </ul>
          <IllustrationNote products={featured.map((item) => item.product)} />
        </section>
      )}
      {categories.length > 0 && <ShoppieIntroduction />}
      {shelves.some((items) => items.length > 0) && (
        <section className="page section">
          <SectionHeading title="One detail at a time." note="One kind of thing, put in order by a single listed value." />
          <div className="reveal mt-10 grid gap-x-12 gap-y-14 md:grid-cols-2 xl:grid-cols-4">
            {SHELVES.map((item, index) => shelves[index]!.length > 0 && <Shelf key={item.kind} shelf={item} items={shelves[index]!} />)}
          </div>
        </section>
      )}
      {categories.length > 0 && (
        <section className="page section">
          <div className="grid items-center bg-paper lg:grid-cols-12">
            <div className="fit fit-shown relative aspect-[3/2] overflow-hidden [--fit-arm:1.25rem] [--fit-rest:1.25rem] lg:order-2 lg:col-span-8">
              <Image src={trio} alt="Three dining chairs from the catalogue standing side by side" fill sizes="(min-width: 64rem) 60vw, 100vw" className="object-cover" />
            </div>
            <div className="px-5 py-10 sm:px-8 lg:col-span-4 lg:px-10">
              <h2 className="title">Put them side by side.</h2>
              <p className="mt-3 max-w-[38ch] text-charcoal">Choose two or three and see only what sets them apart.</p>
              <Link href="/compare" className="button-primary mt-7">Compare</Link>
            </div>
          </div>
        </section>
      )}
      <RecentlyViewed />
    </>
  );
}
