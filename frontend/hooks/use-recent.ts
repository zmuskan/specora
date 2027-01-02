"use client";

import { useMemo, useSyncExternalStore } from "react";

export type RecentItem = { id: string; title: string; brand: string; category?: string; image_url?: string | null };

const KEY = "specora-recent";
const LIMIT = 6;

function read(): string {
  try {
    return window.localStorage.getItem(KEY) ?? "[]";
  } catch {
    return "[]"; // storage is blocked
  }
}

function parse(stored: string): RecentItem[] {
  try {
    const value: unknown = JSON.parse(stored);
    if (!Array.isArray(value)) return [];
    return value
      .filter((v): v is RecentItem => [v?.id, v?.title, v?.brand].every((part) => typeof part === "string"))
      .slice(0, LIMIT);
  } catch {
    return [];
  }
}

const subscribe = (listener: () => void) => {
  window.addEventListener("storage", listener);
  return () => window.removeEventListener("storage", listener);
};

/** Kept in this browser only. Prices are left out because they could go stale. */
export function useRecent(): RecentItem[] {
  const stored = useSyncExternalStore(subscribe, read, () => "[]");
  return useMemo(() => parse(stored), [stored]);
}

export function remember(item: RecentItem) {
  try {
    const next = [item, ...parse(read()).filter((other) => other.id !== item.id)].slice(0, LIMIT);
    window.localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    // Without storage there is no history. Nothing depends on it.
  }
}
