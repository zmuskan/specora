"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { ArrowIcon, CloseIcon, FitIcon } from "@/components/common/icons";
import { useShop, type Shopping } from "@/hooks/use-shop";
import { api, ApiError } from "@/lib/api";
import { EMPTY_STATE, searchHref, stateKey } from "@/lib/search-state";
import { countOf } from "@/lib/words";
import type { ChatResponse } from "@/types/api";

import { Reply } from "./reply";

type Turn =
  | { id: number; from: "shopper"; text: string }
  | { id: number; from: "shoppie"; reply: ChatResponse }
  | { id: number; from: "failure"; text: string; question: string };

const STARTERS = ["Show me Bluetooth speakers", "Find a coffee machine for a small kitchen", "I need a black desk under 120 cm wide", "What does thread count mean?"];
const KEY = "specora-shoppie";
const KEPT = 24;
const THESE = /\b(?:these|those|both|them)\b/i;

function readTurns(): Turn[] {
  if (typeof window === "undefined") return [];
  try {
    const value: unknown = JSON.parse(window.sessionStorage.getItem(KEY) ?? "[]");
    return Array.isArray(value) ? (value as Turn[]).filter((turn) => turn.from !== "shoppie" || Array.isArray(turn.reply?.reply?.claims)) : [];
  } catch {
    return [];
  }
}

/** Next questions that fit what is on the table. Each is one the assistant can answer from what these products list. */
function nextQuestions({ state, total }: Pick<Shopping, "state" | "total">, last: ChatResponse | null): string[] {
  const shown = state.last_results.length;
  const facts = new Set(last?.products.flatMap((product) => product.highlights.filter((item) => item.listed).map((item) => item.key)));
  const priced = last?.products.some((product) => product.price !== null) ?? false;
  const phones = facts.has("battery_mah");
  return [
    last?.intent !== "compare" && shown > 1 && "Compare the first two",
    last?.intent === "product_question" && "Show me something similar",
    shown > 1 && (phones || facts.has("battery_hours")) && !(last?.intent === "compare" && last.reply.claims.length === 1) && "Which one has the better battery?",
    last?.intent === "compare" && phones && "What does refresh rate mean?",
    phones && !state.constraints.in_stock && total > 1 && "Only in stock",
    priced && state.sort_by !== "price_low" && total > 1 && "Show cheaper alternatives",
    total > 1 && state.sort_by !== "weight_low" && facts.has("weight_kg") && "Lightest first",
    total > 1 && state.sort_by !== "capacity_high" && facts.has("capacity_l") && "Largest capacity first",
    total > 1 && state.sort_by !== "width_low" && facts.has("width_cm") && "Narrowest first",
  ].filter((item): item is string => Boolean(item)).slice(0, 3);
}

export function Shoppie() {
  const { assistantOpen, setAssistantOpen, askerRef, compare, shopping, setShopping } = useShop();
  const router = useRouter();
  const path = usePathname();
  // Nothing here is rendered until the panel is opened, so reading storage at once is safe.
  const [turns, setTurns] = useState<Turn[]>(readTurns);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const opener = useRef<Element | null>(null);
  const request = useRef<AbortController | null>(null);

  useEffect(() => {
    try {
      window.sessionStorage.setItem(KEY, JSON.stringify(turns.slice(-KEPT)));
    } catch {
      // Without storage the conversation lasts until the page is reloaded.
    }
  }, [turns]);

  useEffect(() => {
    if (!assistantOpen) return;
    opener.current = document.activeElement;
    input.current?.focus();
    return () => {
      request.current?.abort(); // an answer must not move the page after the panel is closed
      if (opener.current instanceof HTMLElement && opener.current.isConnected) opener.current.focus();
    };
  }, [assistantOpen]);

  // Keep the latest question at the top, so its answer is read from the start.
  useEffect(() => {
    const questions = log.current?.querySelectorAll<HTMLElement>("[data-question]");
    const latest = questions?.[questions.length - 1];
    if (latest) log.current?.scrollTo({ top: latest.offsetTop - log.current.offsetTop - 24 });
  }, [turns, busy, assistantOpen]);

  async function ask(message: string, fresh = false) {
    const asked = message.trim();
    if (!asked || busy) return;
    const before = (!fresh && shopping?.state) || EMPTY_STATE;
    // "These two" means the ones being compared, or the one whose page is open.
    const page = /^\/products\/([^/]+)/.exec(path)?.[1];
    const focus = page ? [decodeURIComponent(page)] : THESE.test(asked) || path === "/compare" ? compare.map((item) => item.id) : [];
    const controller = new AbortController();
    request.current = controller;
    const add = (turn: Omit<Extract<Turn, { from: "shoppie" }>, "id"> | Omit<Extract<Turn, { from: "failure" }>, "id">) =>
      setTurns((all) => [...all, { ...turn, id: (all.at(-1)?.id ?? 0) + 1 } as Turn]);
    setText("");
    setBusy(true);
    setTurns((all) => {
      // Trying again replaces the attempt that failed.
      const kept = all.at(-1)?.from === "failure" ? all.slice(0, -2) : all;
      return [...kept, { id: (all.at(-1)?.id ?? 0) + 1, from: "shopper", text: asked }];
    });
    try {
      const reply = await api.chat(asked, before, focus, controller.signal);
      const moved = stateKey(reply.state) !== stateKey(before) || fresh;
      const searched = reply.intent === "search" || reply.intent === "reset";
      add({ from: "shoppie", reply });
      // Labels and the count come from the results page, which the conversation moves along with it.
      setShopping({
        state: reply.state, asked: moved ? null : shopping?.asked,
        labels: moved ? [] : (shopping?.labels ?? []), total: reply.total ?? shopping?.total ?? 0,
      });
      if (moved || (searched && path !== "/search")) router.push(searchHref(reply.state), { scroll: false });
    } catch (error) {
      add({ from: "failure", question: asked, text: error instanceof ApiError ? error.message : "Something went wrong. Please try again." });
    }
    setBusy(false);
    if (!controller.signal.aborted) input.current?.focus();
  }

  function startOver() {
    setTurns([]);
    setShopping(null);
    if (path === "/search") router.push("/search", { scroll: false });
    input.current?.focus();
  }

  // Lets any "ask about this" link on the site put a question here.
  useEffect(() => {
    askerRef.current = (question, fresh) => void ask(question, fresh);
  });

  if (!assistantOpen) return null;

  const last = turns.at(-1);
  const answer = last?.from === "shoppie" ? last.reply : null;
  const now = shopping ?? { state: EMPTY_STATE, labels: [], total: 0 };
  // Filters changed by hand since the last answer. What was said above may no longer hold.
  const outdated = !busy && answer !== null && stateKey(answer.state) !== stateKey(now.state);
  const suggestions = busy || last?.from === "failure" ? [] : turns.length === 0 ? STARTERS : nextQuestions(now, outdated ? null : answer);

  // Wide screens have room for the page beside the panel. Smaller ones don't.
  const leave = () => {
    if (!window.matchMedia("(min-width: 80rem)").matches) setAssistantOpen(false);
  };

  return (
    <section
      role="dialog" aria-label="Shoppie, shopping guide"
      onKeyDown={(event) => event.key === "Escape" && setAssistantOpen(false)}
      className="panel-in fixed inset-y-0 right-0 z-40 flex w-full flex-col border-hairline bg-porcelain sm:w-[26rem] sm:border-l"
    >
      <header className="border-b border-hairline py-3 pl-6 pr-2.5">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2.5 font-serif text-[1.75rem] leading-tight tracking-[-0.01em]"><FitIcon on className="size-5 text-forest" />Shoppie</h2>
          <button type="button" aria-label="Close Shoppie" onClick={() => setAssistantOpen(false)} className="inline-flex size-11 items-center justify-center transition-colors hover:text-forest"><CloseIcon /></button>
        </div>
        {now.labels.length > 0 || turns.length > 0 ? (
          <div className="flex items-baseline justify-between gap-4 pr-3.5 text-caption">
            <p className="min-w-0 text-charcoal">{now.labels.length > 0 ? <><span className="sr-only">Looking for: </span>{now.labels.join(" · ")}</> : "No requirements yet."}</p>
            <button type="button" onClick={startOver} disabled={busy} className="text-link min-h-9 shrink-0">Start over</button>
          </div>
        ) : (
          <p className="text-caption text-charcoal">Answers come from the catalogue.</p>
        )}
      </header>
      <div ref={log} role="log" aria-live="polite" tabIndex={0} aria-label="Conversation" className="flex-1 space-y-7 overflow-y-auto overscroll-contain px-6 py-6 -outline-offset-2">
        {turns.length === 0 && <p className="max-w-[30ch] font-serif text-[1.375rem] leading-snug">What are you looking for? Start anywhere.</p>}
        {turns.map((turn) =>
          turn.from === "shopper" ? (
            <p key={turn.id} data-question className="border-l border-forest pl-3.5 font-medium">{turn.text}</p>
          ) : turn.from === "shoppie" ? (
            <Reply key={turn.id} reply={turn.reply} onLeave={leave} onAsk={turn === last && !busy && !outdated ? (message) => void ask(message) : undefined} />
          ) : (
            <div key={turn.id} role="alert">
              <p>{turn.text}</p>
              <button type="button" disabled={busy} onClick={() => void ask(turn.question)} className="button-quiet mt-3">Try again</button>
            </div>
          ),
        )}
        {busy && <p className="animate-pulse text-charcoal">Checking the catalogue…</p>}
        {outdated && (
          <p className="bg-moss px-3.5 py-2.5 text-sm">
            Your requirements changed after that answer. {countOf(now.total)} {now.total === 1 ? "fits" : "fit"} now, and I&rsquo;ll answer from those.
          </p>
        )}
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
        <input ref={input} id="shoppie-message" className="h-13 min-w-0 flex-1 bg-transparent px-4 text-base outline-none placeholder:text-charcoal sm:text-[0.9375rem]" maxLength={500} autoComplete="off" value={text} onChange={(event) => setText(event.target.value)} placeholder="A desk under 120 cm wide" />
        <button type="submit" aria-label="Send" className="inline-flex size-10 items-center justify-center rounded-[2px] bg-ink text-white transition-colors not-disabled:hover:bg-forest disabled:cursor-not-allowed disabled:bg-transparent disabled:text-grey" disabled={busy || !text.trim()}><ArrowIcon /></button>
      </form>
    </section>
  );
}
