import type { Metadata } from "next";
import Link from "next/link";

import { MessagePanel } from "@/components/common/message-panel";
import { TryAgain } from "@/components/common/try-again";
import { FilterDrawer, FilterSidebar } from "@/components/filters/filter-panel";
import { IllustrationNote } from "@/components/products/illustration-note";
import { ActiveFilters } from "@/components/search/active-filters";
import { FilterEffects } from "@/components/search/filter-effects";
import { Pagination } from "@/components/search/pagination";
import { ResultCard } from "@/components/search/result-card";
import { SearchField } from "@/components/search/search-field";
import { SharePageState } from "@/components/search/share-page-state";
import { SortSelect } from "@/components/search/sort-select";
import { ApiError } from "@/lib/api";
import { activeChips, readSearchParams, searchHref, withoutRequirement } from "@/lib/search-state";
import { load } from "@/lib/server-api";
import { sortOptions } from "@/lib/sorting";
import { countOf } from "@/lib/words";

export const metadata: Metadata = { title: "Search" };

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

export default async function SearchPage({ searchParams }: Props) {
  const raw = await searchParams;
  const params = readSearchParams(raw);
  // Once a filter is changed by hand, the address holds the filters and the sentence they came from.
  const changed = params.get("interpret") === "false";
  const asked = (changed ? [raw.asked].flat()[0]?.slice(0, 500) : params.get("q")?.trim()) || null;
  let result, options, categories;
  try {
    [result, categories] = await Promise.all([load("/search", { query: params }), load("/categories")]);
    // Which filters make sense depends on the shelf the search settled on.
    const { categories: shelves, kinds } = result.state.constraints;
    options = await load("/filters", { query: new URLSearchParams([...shelves.map((key) => ["categories", key]), ...kinds.map((key) => ["kinds", key])]) });
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    const invalid = error.status === 422;
    return (
      <div className="page pt-10">
        <MessagePanel
          title={invalid ? "That search link isn't valid" : error.status === 429 ? "That was a lot of searches" : "We couldn't search just now"}
          actions={
            <>
              {!invalid && <TryAgain />}
              <Link href="/search" className={invalid ? "button-primary" : "button-quiet"}>See everything</Link>
            </>
          }
        >
          {invalid ? "One of its filters has a value we can't use." : error.message}
        </MessagePanel>
      </div>
    );
  }

  const chips = activeChips(result.state, result.filters, asked);
  const narrowed = chips.length > 0;
  const { total, relaxed } = result;
  const orders = sortOptions(options, result.state.sort_by);
  const only = result.filters.length === 1 ? result.filters[0]! : null;
  const heading = only && ["categories", "kinds"].includes(only.key) ? only.label : "What fits";
  const matches = narrowed || asked;
  return (
    <div className="page pt-8 lg:pt-12">
      <SharePageState
        state={{ ...result.state, last_results: result.items.slice(0, 10).map((item) => item.product.id) }}
        labels={chips.map((chip) => chip.label)} total={total} asked={asked}
      />
      <div className="grid items-end gap-x-12 gap-y-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,28rem)]">
        <div>
          <h1 className="title wrap-anywhere">{asked ? <em>“{asked}”</em> : narrowed ? heading : "Everything in the catalogue"}</h1>
          <p role="status" className="mt-2 text-charcoal">
            {result.status === "clarification" ? "One question first."
              : matches ? `${countOf(total, result.filters)} ${total === 1 ? "matches" : "match"} your search${asked && changed ? ", with your changes" : ""}.`
              : `${countOf(total)}, from ${categories.length} ${categories.length === 1 ? "category" : "categories"}.`}
          </p>
        </div>
        {/* The key starts the field afresh when the address brings a new sentence. */}
        <SearchField key={asked ?? ""} id="results-search" initial={asked ?? ""} />
      </div>

      <div className="mt-8 flex gap-12 border-t border-hairline pt-6 lg:mt-10 lg:pt-8 xl:gap-16">
        <FilterSidebar state={result.state} options={options} categories={categories} asked={asked} />
        <section aria-label="Results" className="@container min-w-0 flex-1">
          <div className="flex items-center justify-between gap-4 lg:hidden">
            <FilterDrawer state={result.state} options={options} categories={categories} asked={asked} count={result.filters.length} total={total} />
            {total > 1 && <SortSelect state={result.state} orders={orders} asked={asked} />}
          </div>
          <div className="flex items-start justify-between gap-6 max-lg:mt-4 max-lg:empty:hidden">
            <ActiveFilters chips={chips} />
            {total > 1 && <div className="ml-auto hidden shrink-0 lg:block"><SortSelect state={result.state} orders={orders} asked={asked} /></div>}
          </div>
          {result.notes.map((note) => <p key={note} className="mt-3 text-sm text-charcoal">{note}</p>)}
          {result.clarification && result.status !== "clarification" && (
            <p className="mt-4 bg-moss px-4 py-3 text-sm">{result.clarification}</p>
          )}
          <FilterEffects steps={result.filters} size={result.catalogue_size} />

          {result.status === "clarification" && (
            <div className="mt-6">
              <MessagePanel title={result.message} actions={<Link href="/search" className="button-quiet">See everything</Link>}>
                Add a detail to your search, or use the filters.
              </MessagePanel>
            </div>
          )}
          {result.catalogue_size === 0 && (
            <div className="mt-6"><MessagePanel title="The shelves are empty">No catalogue has been imported yet, so there is nothing to search.</MessagePanel></div>
          )}
          {result.status === "no_results" && result.catalogue_size > 0 && (
            <div className="mt-6">
              <MessagePanel title="Nothing matches all of that" actions={
                <>
                  {relaxed && <Link href={searchHref(relaxed.keys.reduce(withoutRequirement, result.state), asked)} className="button-primary">Show {relaxed.total.toLocaleString("en-IN")} without {relaxed.labels.length === 1 ? `“${relaxed.labels[0]}”` : "those"}</Link>}
                  <Link href="/search" className="button-quiet">Clear everything</Link>
                </>
              }>
                {result.message} {narrowed && !relaxed && "Remove a filter above to widen the search."}
              </MessagePanel>
            </div>
          )}
          {result.status === "success" && result.items.length === 0 && (
            <div className="mt-6">
              <MessagePanel title="There is no such page" actions={<Link href={searchHref(result.state, asked)} className="button-quiet">Go to page 1</Link>} />
            </div>
          )}
          {result.items.length > 0 && (
            <>
              {/* Columns follow the room there is, which shrinks when Shoppie is open. */}
              <ul className="mt-5 grid grid-cols-2 gap-x-4 gap-y-12 @2xl:grid-cols-3 @2xl:gap-x-6 @2xl:gap-y-16 @6xl:grid-cols-4">
                {result.items.map((item, index) => <li key={item.product.id}><ResultCard item={item} explain={narrowed} best={index === 0 && result.page === 1 && narrowed && result.state.sort_by === "recommended"} eager={index < 3} /></li>)}
              </ul>
              <IllustrationNote products={result.items.map((item) => item.product)} className="mt-12" />
            </>
          )}
          <Pagination page={result.page} pageSize={result.page_size} total={total} params={new URLSearchParams(searchHref(result.state, asked).split("?")[1])} />
        </section>
      </div>
    </div>
  );
}
