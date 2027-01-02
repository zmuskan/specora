"use client";

import Link from "next/link";

import { ArrowIcon } from "@/components/common/icons";
import { Evidence } from "@/components/products/evidence";
import { Price } from "@/components/products/price";
import { CompareToggle } from "@/components/products/product-actions";
import { ProductImage } from "@/components/products/product-image";
import { Stock } from "@/components/products/stock";
import { modelName } from "@/lib/brand";
import { compareHref } from "@/lib/compare";
import { searchHref } from "@/lib/search-state";
import type { ChatResponse, ProductCard } from "@/types/api";

type Claims = ChatResponse["reply"]["claims"];

const Facts = ({ claims }: { claims: Claims }) => (
  <ul className="space-y-1.5">{claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}</ul>
);

/** The product the answer is about, shown the way the shop shows a product. */
function Pick({ product, onLeave }: { product: ProductCard; onLeave: () => void }) {
  return (
    <div className="grid grid-cols-[7.5rem_minmax(0,1fr)] gap-x-4">
      <Link href={`/products/${product.id}`} onClick={onLeave} tabIndex={-1} aria-hidden="true" className="fit fit-on block aspect-[4/5] bg-paper transition-colors [--fit-arm:0.625rem] [--fit-close:0.5rem] hover:bg-moss">
        <ProductImage product={product} sizes="7.5rem" decorative />
      </Link>
      <div className="flex flex-col">
        <p className="text-caption text-charcoal">{product.brand}</p>
        <Link href={`/products/${product.id}`} onClick={onLeave} aria-label={product.title} className={`line-clamp-4 font-serif leading-tight tracking-[-0.01em] transition-colors hover:text-forest ${modelName(product.title, product.brand).length > 34 ? "text-lg" : "text-[1.625rem]"}`}>{modelName(product.title, product.brand)}</Link>
        {product.price !== null && <p className="mt-1.5 flex flex-wrap items-baseline gap-x-3"><Price value={product.price_display} /><Stock availability={product.availability} /></p>}
        <div className="mt-auto w-fit"><CompareToggle product={product} /></div>
      </div>
    </div>
  );
}

function Row({ product, onLeave }: { product: ProductCard; onLeave: () => void }) {
  return (
    <li className="border-b border-hairline">
      <Link href={`/products/${product.id}`} onClick={onLeave} className="group/item flex items-center gap-4 py-2.5 transition-colors hover:text-forest">
        <span className="h-16 w-13 shrink-0 bg-paper transition-colors group-hover/item:bg-moss"><ProductImage product={product} sizes="3.25rem" decorative /></span>
        <span className="min-w-0 flex-1">
          <span className="line-clamp-2 text-sm font-semibold leading-snug">{product.title}</span>
          {product.price !== null && <Price value={product.price_display} size="row" />}
        </span>
        <ArrowIcon className="size-4.5 text-grey transition-transform group-hover/item:translate-x-1" />
      </Link>
    </li>
  );
}

export function Reply({ reply, onLeave, onAsk }: { reply: ChatResponse; onLeave: () => void; onAsk?: (message: string) => void }) {
  const { claims, text } = reply.reply;
  // The opening sentence is the shop speaking; each claim after it is a cited fact.
  const lead = claims.length > 0 ? text.slice(0, text.indexOf(claims[0]!.text)).trim() : text;
  const found = reply.intent === "search" || reply.intent === "similar";
  const pick = found || reply.products.length === 1 ? reply.products[0] : undefined;
  const rest = reply.products.slice(pick ? 1 : 0, 3);
  return (
    <div className="space-y-4">
      {lead && <p>{lead}</p>}
      {pick && <Pick product={pick} onLeave={onLeave} />}
      {claims.length > 0 && <Facts claims={claims} />}
      {rest.length > 0 && (
        <div>
          {found && <p className="label pb-2.5">Also worth a look</p>}
          <ul className="border-t border-hairline">{rest.map((product) => <Row key={product.id} product={product} onLeave={onLeave} />)}</ul>
        </div>
      )}
      {reply.notes.map((note) => <p key={note} className="text-caption text-charcoal">{note}</p>)}
      {reply.relaxed && onAsk && (
        <button type="button" onClick={() => onAsk("Drop it")} className="button-primary w-full whitespace-normal py-2">Show {reply.relaxed.total.toLocaleString("en-IN")} without {reply.relaxed.labels.length === 1 ? `“${reply.relaxed.labels[0]}”` : "those"}</button>
      )}
      <div className="flex flex-wrap items-center gap-x-6 empty:hidden">
        {reply.compare_ids.length > 1 && (
          <Link href={compareHref(reply.compare_ids.map((id) => ({ id })))} onClick={onLeave} className="text-link inline-flex min-h-9 items-center">See the full comparison</Link>
        )}
        {reply.intent === "search" && (reply.total ?? 0) > 0 && (
          <Link href={searchHref(reply.state)} onClick={onLeave} className="text-link inline-flex min-h-9 items-center xl:hidden">See all {reply.total?.toLocaleString("en-IN")} results</Link>
        )}
        <Evidence answer={reply.reply} />
      </div>
    </div>
  );
}
