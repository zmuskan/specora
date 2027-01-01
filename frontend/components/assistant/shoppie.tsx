"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { ArrowIcon, CloseIcon } from "@/components/common/icons";
import { Evidence } from "@/components/products/evidence";
import { Price } from "@/components/products/price";
import { ProductImage } from "@/components/products/product-image";
import { useShop } from "@/hooks/use-shop";
import { api, ApiError } from "@/lib/api";
import { searchHref } from "@/lib/search-state";
import type { ChatResponse } from "@/types/api";

type Turn = { id: number; from: "shopper"; text: string } | { id: number; from: "shoppie"; text: string; reply?: ChatResponse };

const STARTERS = ["Find a 5G phone under ₹25,000", "I care most about battery", "Something light with plenty of storage", "What does IP68 mean?"];
const SEARCHES = new Set(["search", "reset"]);

/** Next questions that fit the last reply. Each is one the assistant can answer. */
function nextQuestions(reply: ChatResponse): string[] {
  if (reply.intent === "compare") return ["What does refresh rate mean?", "Show cheaper alternatives"];
  const { state, total } = reply;
  const found = reply.products.length;
  return [
    found > 1 && "Compare the first two",
    !state.constraints.in_stock && "Only in stock",
    state.sort_by !== "price_low" && (total === null || (total ?? 0) > 1) && "Show cheaper alternatives",
    !state.preferences.includes("battery") && "Prioritise battery",
  ].filter((item): item is string => Boolean(item)).slice(0, 3);
}

function Reply({ turn, onLeave }: { turn: Extract<Turn, { from: "shoppie" }>; onLeave: () => void }) {
  const reply = turn.reply;
  const claims = reply?.reply.claims ?? [];
  // The opening sentence is the shop speaking; each claim after it is a cited fact.
  const lead = claims.length > 0 ? turn.text.slice(0, turn.text.indexOf(claims[0]!.text)).trim() : turn.text;
  return (
    <div className="space-y-3">
      {lead && <p>{lead}</p>}
      {claims.length > 0 && <ul className="space-y-1.5">{claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}</ul>}
      {reply?.notes.map((note) => <p key={note} className="text-charcoal">{note}</p>)}
      {reply && reply.products.length > 0 && (
        <ul className="border-t border-hairline">
          {reply.products.slice(0, 3).map((product) => (
            <li key={product.id} className="border-b border-hairline">
              <Link href={`/products/${product.id}`} onClick={onLeave} className="group/item flex items-center gap-4 py-2.5 transition-colors hover:text-forest">
                <span className="h-16 w-13 shrink-0 bg-paper transition-colors group-hover/item:bg-moss"><ProductImage product={product} sizes="3.25rem" decorative /></span>
                <span className="min-w-0 flex-1">
                  <span className="block font-semibold">{product.title}</span>
                  <Price value={product.price_display} size="row" />
                </span>
                <ArrowIcon className="size-4.5 text-grey transition-transform group-hover/item:translate-x-1" />
              </Link>
            </li>
          ))}
        </ul>
      )}
      {reply && reply.compare_ids.length > 1 && (
        <Link href={`/compare?ids=${reply.compare_ids.join(",")}`} onClick={onLeave} className="text-link inline-flex min-h-9 items-center">See the full comparison</Link>
      )}
      {reply?.intent === "search" && (reply.total ?? 0) > 0 && (
        <Link href={searchHref(reply.state)} onClick={onLeave} className="text-link inline-flex min-h-9 items-center xl:hidden">See all {reply.total} results</Link>
      )}
      {reply && <Evidence answer={reply.reply} />}
    </div>
  );
}

export function Shoppie() {
  const { assistantOpen, setAssistantOpen, askerRef, pageState } = useShop();
  const router = useRouter();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const opener = useRef<Element | null>(null);

  useEffect(() => {
    if (!assistantOpen) return;
    opener.current = document.activeElement;
    input.current?.focus();
    return () => {
      if (opener.current instanceof HTMLElement && opener.current.isConnected) opener.current.focus();
    };
  }, [assistantOpen]);

  // Keep the latest question at the top, so its answer is read from the start.
  useEffect(() => {
    const questions = log.current?.querySelectorAll<HTMLElement>("[data-question]");
    const latest = questions?.[questions.length - 1];
    if (latest) log.current?.scrollTo({ top: latest.offsetTop - log.current.offsetTop - 24 });
  }, [turns, busy]);

  async function ask(message: string) {
    const asked = message.trim();
    if (!asked || busy) return;
    setText("");
    setBusy(true);
    setTurns((all) => [...all, { id: all.length, from: "shopper", text: asked }]);
    try {
      const reply = await api.chat(asked, pageState);
      setTurns((all) => [...all, { id: all.length, from: "shoppie", text: reply.reply.text, reply }]);
      // The filters on the page follow the conversation.
      if (SEARCHES.has(reply.intent)) router.push(searchHref(reply.state), { scroll: false });
    } catch (error) {
      const problem = error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
      setTurns((all) => [...all, { id: all.length, from: "shoppie", text: problem }]);
    }
    setBusy(false);
    input.current?.focus();
  }

  // Lets any "ask about this" link on the site put a question here.
  useEffect(() => {
    askerRef.current = (question) => void ask(question);
  });

  const last = turns.at(-1);
  const suggestions = busy ? [] : turns.length === 0 ? STARTERS : last?.from === "shoppie" && last.reply ? nextQuestions(last.reply) : [];

  // Wide screens have room for the page beside the panel. Smaller ones don't.
  const leave = () => {
    if (!window.matchMedia("(min-width: 80rem)").matches) setAssistantOpen(false);
  };

  if (!assistantOpen) return null;
  return (
    <section
      role="dialog" aria-label="Shoppie, shopping guide"
      onKeyDown={(event) => event.key === "Escape" && setAssistantOpen(false)}
      className="panel-in fixed inset-y-0 right-0 z-40 flex w-full flex-col border-hairline bg-porcelain sm:w-[26rem] sm:border-l"
    >
      <header className="flex items-start justify-between border-b border-hairline py-3 pl-6 pr-2.5">
        <div>
          <h2 className="font-serif text-[1.75rem] leading-tight tracking-[-0.01em]">Shoppie</h2>
          <p className="text-caption text-charcoal">Answers come from the catalogue.</p>
        </div>
        <button type="button" aria-label="Close Shoppie" onClick={() => setAssistantOpen(false)} className="inline-flex size-11 items-center justify-center transition-colors hover:text-forest"><CloseIcon /></button>
      </header>
      <div ref={log} role="log" aria-live="polite" tabIndex={0} aria-label="Conversation" className="flex-1 space-y-7 overflow-y-auto overscroll-contain px-6 py-6 -outline-offset-2">
        {turns.length === 0 && <p className="max-w-[30ch] font-serif text-[1.375rem] leading-snug">What should your next phone do well? Start anywhere.</p>}
        {turns.map((turn) =>
          turn.from === "shopper" ? (
            <p key={turn.id} data-question className="ml-auto w-fit max-w-[85%] rounded-[2px] bg-moss px-3.5 py-2.5">{turn.text}</p>
          ) : (
            <Reply key={turn.id} turn={turn} onLeave={leave} />
          ),
        )}
        {busy && <p className="animate-pulse text-charcoal">Checking the catalogue…</p>}
        {suggestions.length > 0 && (
          <ul aria-label="Suggested questions" className="border-t border-hairline">
            {suggestions.map((suggestion) => (
              <li key={suggestion}>
                <button type="button" onClick={() => void ask(suggestion)} className="group/next flex min-h-11 w-full items-center justify-between gap-4 border-b border-hairline py-2 text-left text-charcoal transition-colors hover:border-ink hover:text-ink">
                  {suggestion}
                  <ArrowIcon className="size-4 text-grey transition-transform group-hover/next:translate-x-1" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <form
        onSubmit={(event: FormEvent) => { event.preventDefault(); void ask(text); }}
        className="m-4 flex items-center rounded-[2px] border border-grey bg-white/55 pr-1.5 transition-colors focus-within:border-ink focus-within:bg-white"
      >
        <label htmlFor="shoppie-message" className="sr-only">Message to Shoppie</label>
        <input ref={input} id="shoppie-message" className="h-13 min-w-0 flex-1 bg-transparent px-4 text-base outline-none placeholder:text-charcoal sm:text-[0.9375rem]" maxLength={500} autoComplete="off" value={text} onChange={(event) => setText(event.target.value)} placeholder="Under ₹30,000 with 8GB RAM" />
        <button type="submit" aria-label="Send" className="inline-flex size-10 items-center justify-center rounded-[2px] bg-ink text-white transition-colors not-disabled:hover:bg-forest disabled:cursor-not-allowed disabled:bg-transparent disabled:text-grey" disabled={busy || !text.trim()}><ArrowIcon /></button>
      </form>
    </section>
  );
}
