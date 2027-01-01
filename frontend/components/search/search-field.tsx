"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition, type FormEvent } from "react";

import { ArrowIcon, BusyIcon, SearchIcon } from "@/components/common/icons";
import { queryHref } from "@/lib/shortcuts";

type Props = { id: string; initial?: string; large?: boolean; tone?: "quiet" | "bright"; autoFocus?: boolean; onSearch?: () => void };

export function SearchField({ id, initial = "", large = false, tone = "quiet", autoFocus = false, onSearch }: Props) {
  const router = useRouter();
  const [query, setQuery] = useState(initial);
  const [searching, startSearch] = useTransition();

  function submit(event: FormEvent) {
    event.preventDefault();
    // With nothing typed this shows every phone.
    startSearch(() => router.push(queryHref(query.trim())));
    onSearch?.();
  }

  return (
    <form
      action="/search" role="search" onSubmit={submit} aria-busy={searching}
      className={`flex w-full items-center rounded-[2px] border transition-[border-color,background-color,box-shadow] duration-300 ${tone === "bright" ? "border-porcelain bg-porcelain" : "border-grey bg-white/55 hover:border-charcoal"} focus-within:border-ink focus-within:bg-white focus-within:shadow-[0_10px_30px_-18px_rgb(36_37_34/0.45)] ${large ? "h-16 pl-4 pr-1.5 sm:pl-5 sm:pr-2" : "h-12 pl-4 pr-1"}`}
    >
      <SearchIcon className="size-5 text-charcoal" />
      <label htmlFor={id} className="sr-only">Describe the phone you need</label>
      <input
        id={id} name="q" value={query} onChange={(event) => setQuery(event.target.value)}
        maxLength={500} autoComplete="off" autoFocus={autoFocus} enterKeyHint="search"
        placeholder="What kind of phone are you looking for?"
        className={`h-full min-w-0 flex-1 bg-transparent px-2 text-base sm:px-3.5 text-ellipsis outline-none placeholder:text-charcoal max-sm:placeholder:text-[clamp(0.75rem,3.35vw,0.8125rem)] max-sm:placeholder:tracking-[-0.015em] ${large ? "sm:text-[1.0625rem] lg:max-xl:placeholder:text-sm" : "sm:text-[0.9375rem]"}`}
      />
      <button
        type="submit" aria-label="Search" disabled={searching}
        className={`group/go inline-flex shrink-0 items-center justify-center rounded-[2px] transition-colors hover:bg-ink hover:text-white ${large ? "size-11 sm:size-12" : "size-10"}`}
      >
        {searching ? <BusyIcon /> : <ArrowIcon className="size-5 transition-transform group-hover/go:translate-x-0.5" />}
      </button>
    </form>
  );
}
