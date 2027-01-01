"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { Evidence } from "@/components/products/evidence";
import { useShop } from "@/hooks/use-shop";
import { api, ApiError } from "@/lib/api";
import { searchHref } from "@/lib/search-state";
import type { ChatResponse } from "@/types/api";

type Turn = { id: number; from: "shopper"; text: string } | { id: number; from: "shoppie"; text: string; reply?: ChatResponse };

const STARTERS = ["Find a 5G phone under ₹25,000", "I care most about battery", "What does IP68 mean?"];
const SEARCHES = new Set(["search", "reset"]);

function Reply({ turn, onLeave }: { turn: Extract<Turn, { from: "shoppie" }>; onLeave: () => void }) {
  const reply = turn.reply;
  const claims = reply?.reply.claims ?? [];
  // The opening sentence is the shop speaking; each claim after it is a cited fact.
  const lead = claims.length > 0 ? turn.text.slice(0, turn.text.indexOf(claims[0]!.text)).trim() : turn.text;
  return (
    <div className="max-w-[92%] space-y-2 border border-line bg-paper px-3.5 py-3 text-sm">
      {lead && <p>{lead}</p>}
      {claims.length > 0 && <ul className="space-y-1">{claims.map((claim) => <li key={claim.text}>{claim.text}</li>)}</ul>}
      {reply?.notes.map((note) => <p key={note} className="text-muted">{note}</p>)}
      {reply && reply.products.length > 0 && (
        <ul className="divide-y divide-line border-y border-line">
          {reply.products.slice(0, 3).map((product) => (
            <li key={product.id}>
              <Link href={`/products/${product.id}`} onClick={onLeave} className="flex min-h-11 items-center justify-between gap-3 hover:text-brand">
                <span className="font-semibold">{product.title}</span>
                <span className="shelf-label text-sm">{product.price_display}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {reply && reply.compare_ids.length > 1 && (
        <Link href={`/compare?ids=${reply.compare_ids.join(",")}`} onClick={onLeave} className="text-link inline-flex min-h-9 items-center">See the full comparison</Link>
      )}
      {reply?.intent === "search" && (reply.total ?? 0) > 0 && (
        <Link href={searchHref(reply.state)} onClick={onLeave} className="text-link inline-flex min-h-9 items-center lg:hidden">See all {reply.total} results</Link>
      )}
      {reply && <Evidence answer={reply.reply} />}
    </div>
  );
}

export function Shoppie() {
  const { assistantOpen, setAssistantOpen, pageState } = useShop();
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

  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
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

  const leave = () => {
    if (!window.matchMedia("(min-width: 64rem)").matches) setAssistantOpen(false);
  };

  if (!assistantOpen) {
    return (
      <button type="button" onClick={() => setAssistantOpen(true)} className="fixed bottom-2 right-3 z-30 min-h-12 rounded-md bg-ink px-4 text-sm font-bold text-white shadow-lg hover:bg-brand sm:right-5">
        Ask Shoppie
      </button>
    );
  }
  return (
    <section
      role="dialog"
      aria-label="Shoppie, shopping guide"
      onKeyDown={(event) => event.key === "Escape" && setAssistantOpen(false)}
      className="fixed inset-0 z-40 flex flex-col border-line bg-card sm:inset-y-auto sm:bottom-4 sm:left-auto sm:right-4 sm:h-[min(38rem,calc(100dvh-6rem))] sm:w-96 sm:border sm:shadow-2xl"
    >
      <header className="flex items-center justify-between bg-brand py-2 pl-4 pr-2 text-white">
        <div>
          <h2 className="text-lg font-bold leading-tight">Shoppie</h2>
          <p className="text-xs text-[#d9e9e2]">Answers come from the catalogue</p>
        </div>
        <button type="button" aria-label="Close Shoppie" onClick={() => setAssistantOpen(false)} className="size-11 rounded-md text-2xl leading-none outline-white hover:bg-brand-dark">×</button>
      </header>
      <div ref={log} role="log" aria-live="polite" tabIndex={0} aria-label="Conversation" className="flex-1 space-y-3 overflow-y-auto p-4">
        {turns.length === 0 && (
          <div className="text-sm">
            <p>Tell me your budget and your must-haves. You can change your mind as we go.</p>
            <ul className="mt-3 space-y-2">
              {STARTERS.map((starter) => (
                <li key={starter}><button type="button" onClick={() => ask(starter)} className="button-quiet w-full justify-start text-left">{starter}</button></li>
              ))}
            </ul>
          </div>
        )}
        {turns.map((turn) =>
          turn.from === "shopper" ? (
            <p key={turn.id} className="ml-auto w-fit max-w-[85%] bg-brand px-3.5 py-2.5 text-sm text-white">{turn.text}</p>
          ) : (
            <Reply key={turn.id} turn={turn} onLeave={leave} />
          ),
        )}
        {busy && <p className="text-sm text-muted">Checking the catalogue…</p>}
      </div>
      <form onSubmit={(event: FormEvent) => { event.preventDefault(); void ask(text); }} className="flex gap-2 border-t border-line p-3">
        <label htmlFor="shoppie-message" className="sr-only">Message to Shoppie</label>
        <input ref={input} id="shoppie-message" className="field flex-1" maxLength={500} autoComplete="off" value={text} onChange={(event) => setText(event.target.value)} placeholder="Under ₹30,000 with 8GB RAM" />
        <button type="submit" className="button-primary" disabled={busy || !text.trim()}>Send</button>
      </form>
    </section>
  );
}
