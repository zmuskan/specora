import type { Metadata } from "next";
import Link from "next/link";

import { MessagePanel } from "@/components/common/message-panel";
import { Filters } from "@/components/filters/filter-panel";
import { ActiveFilters } from "@/components/search/active-filters";
import { FilterEffects } from "@/components/search/filter-effects";
import { Pagination } from "@/components/search/pagination";
import { ResultCard } from "@/components/search/result-card";
import { SharePageState } from "@/components/search/share-page-state";
import { SortSelect } from "@/components/search/sort-select";
import { ApiError } from "@/lib/api";
import { activeChips, readSearchParams, stateToParams } from "@/lib/search-state";
import { load } from "@/lib/server-api";

export const metadata: Metadata = { title: "Search phones" };

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

export default async function SearchPage({ searchParams }: Props) {
  const params = readSearchParams(await searchParams);
  const asked = params.get("interpret") === "false" ? null : params.get("q");
  let result, options;
  try {
    [result, options] = await Promise.all([load("/search", { query: params }), load("/filters")]);
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    const invalid = error.status === 422;
    return (
      <div className="page py-10">
        <MessagePanel
          title={invalid ? "That search link isn't valid" : error.status === 429 ? "That was a lot of searches" : "We couldn't search just now"}
          actions={<Link href="/search" className="button-primary">See all phones</Link>}
        >
          {invalid ? "One of its filters has a value we can't use." : error.message}
        </MessagePanel>
      </div>
    );
  }

  const chips = activeChips(result.state, result.filters);
  const narrowed = chips.length > 0;
  return (
    <div className="page py-8">
      <SharePageState state={{ ...result.state, last_results: result.items.slice(0, 10).map((item) => item.product.id) }} />
      <h1 className="text-3xl font-bold">{asked ? `“${asked}”` : narrowed ? "Matching phones" : "All phones"}</h1>
      <p role="status" className="mt-1 text-muted">
        {result.status === "clarification" ? "One question first." : `${result.total} of ${result.catalogue_size} phones`}
      </p>
      <div className="mt-6 flex flex-col gap-6 lg:flex-row lg:gap-8">
        <Filters state={result.state} options={options} count={result.filters.length} />
        <section aria-label="Results" className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <ActiveFilters chips={chips} />
            {result.total > 1 && <div className="ml-auto"><SortSelect state={result.state} /></div>}
          </div>
          {result.notes.map((note) => <p key={note} className="mt-3 text-sm text-muted">{note}</p>)}
          {result.clarification && result.status !== "clarification" && (
            <p className="mt-3 border-l-4 border-label bg-card px-4 py-3 text-sm">{result.clarification}</p>
          )}
          <div className="mt-2"><FilterEffects steps={result.filters} size={result.catalogue_size} /></div>

          {result.status === "clarification" && (
            <div className="mt-4">
              <MessagePanel title={result.message} actions={<Link href="/search" className="button-quiet">See all phones</Link>}>
                Add a detail to your search, or use the filters.
              </MessagePanel>
            </div>
          )}
          {result.status === "no_results" && (
            <div className="mt-4">
              <MessagePanel title="Nothing matches all of that" actions={<Link href="/search" className="button-quiet">Clear everything</Link>}>
                {result.message} {narrowed && "Remove a filter above to widen the search."}
              </MessagePanel>
            </div>
          )}
          {result.status === "success" && result.items.length === 0 && (
            <div className="mt-4">
              <MessagePanel title="There is no such page" actions={<Link href={`/search?${stateToParams(result.state)}`} className="button-quiet">Go to page 1</Link>} />
            </div>
          )}
          {result.items.length > 0 && (
            <ul className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {result.items.map((item) => <li key={item.product.id}><ResultCard item={item} explain={narrowed} /></li>)}
            </ul>
          )}
          <Pagination page={result.page} pageSize={result.page_size} total={result.total} params={stateToParams(result.state)} />
        </section>
      </div>
    </div>
  );
}
