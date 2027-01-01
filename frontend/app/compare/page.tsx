import type { Metadata } from "next";
import Link from "next/link";

import { MessagePanel } from "@/components/common/message-panel";
import { TryAgain } from "@/components/common/try-again";
import { CompareEmpty } from "@/components/comparison/compare-empty";
import { CompareTable } from "@/components/comparison/compare-table";
import { ApiError } from "@/lib/api";
import { load } from "@/lib/server-api";
import type { CompareResponse } from "@/types/api";

export const metadata: Metadata = { title: "Compare phones" };

export default async function ComparePage({ searchParams }: { searchParams: Promise<{ ids?: string | string[] }> }) {
  const raw = (await searchParams).ids;
  const ids = [...new Set(String(raw ?? "").split(",").filter(Boolean))].slice(0, 3);
  let data: CompareResponse | null = null;
  let problem: string | null = null;
  if (ids.length > 1) {
    try {
      data = await load("/compare", { body: { product_ids: ids } });
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      problem = error.status === 422 ? "That link isn't valid." : error.message;
    }
  }
  return (
    <div className="page pt-8 lg:pt-12">
      <h1 className="title mb-8">Side by side</h1>
      {problem && <MessagePanel title="We can't compare those" actions={<><TryAgain /><Link href="/search" className="button-quiet">See all phones</Link></>}>{problem}</MessagePanel>}
      {data && <CompareTable data={data} />}
      {!problem && !data && <CompareEmpty />}
    </div>
  );
}
