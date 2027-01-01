"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

export function SearchBox({ compact = false }: { compact?: boolean }) {
  const router = useRouter();
  const [query, setQuery] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    const text = query.trim();
    router.push(text ? `/search?q=${encodeURIComponent(text)}` : "/search");
    setQuery("");
  }

  const id = compact ? "site-search" : "home-search";
  return (
    <form action="/search" role="search" onSubmit={submit} className="flex w-full">
      <label htmlFor={id} className="sr-only">Describe the phone you need</label>
      <input
        id={id}
        name="q"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        maxLength={500}
        autoComplete="off"
        placeholder={compact ? "Search, or describe what you need" : "5G phone under ₹25,000 with 8GB RAM"}
        className={`min-w-0 flex-1 rounded-l-md border border-r-0 border-[#87918b] bg-white px-4 placeholder:text-muted ${compact ? "h-11 text-base sm:text-sm" : "h-14 text-base sm:text-lg"}`}
      />
      <button type="submit" className={`shrink-0 rounded-r-md bg-brand px-5 font-semibold text-white hover:bg-brand-dark ${compact ? "h-11 text-sm" : "h-14 sm:px-8"}`}>
        Search
      </button>
    </form>
  );
}
