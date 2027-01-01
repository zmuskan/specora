"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { ChevronIcon, CloseIcon, SearchIcon } from "@/components/common/icons";
import { MobileMenu } from "@/components/navigation/mobile-menu";
import { ShopLinks, type ShopLinksData } from "@/components/navigation/shop-links";
import { SearchField } from "@/components/search/search-field";
import { SearchShortcuts } from "@/components/search/search-shortcuts";
import { useDarkScene } from "@/hooks/use-dark-scene";
import { useShop } from "@/hooks/use-shop";
import { compareHref } from "@/lib/compare";

import { Wordmark } from "./wordmark";

const ITEM = "relative inline-flex min-h-11 items-center gap-1.5 whitespace-nowrap text-sm font-medium transition-colors hover:text-forest in-[.on-dark]:hover:text-white after:absolute after:inset-x-0 after:bottom-1.5 after:h-px after:origin-left after:scale-x-0 after:bg-current after:transition-transform aria-[current]:after:scale-x-100 aria-expanded:after:scale-x-100";

export function Header(props: ShopLinksData) {
  const path = usePathname();
  const { cart, askShoppie, compare } = useShop();
  const [panel, setPanel] = useState<"discover" | "search" | null>(null);
  const scene = useDarkScene(path === "/");
  const dark = scene !== "none" && !panel;
  const root = useRef<HTMLElement>(null);
  const opener = useRef<HTMLButtonElement | null>(null);
  const count = cart?.item_count ?? 0;
  // The sentence behind the results on show, so it can be reworded.
  const current = () => {
    const address = new URLSearchParams(window.location.search);
    return path === "/search" ? (address.get("asked") ?? (address.get("interpret") === "false" ? "" : address.get("q")) ?? "") : "";
  };
  const close = () => setPanel(null);
  const toggle = (name: "discover" | "search", button: HTMLButtonElement) => {
    opener.current = button;
    setPanel(panel === name ? null : name);
  };

  useEffect(() => {
    if (!panel) return;
    const outside = (event: Event) => {
      if (!root.current?.contains(event.target as Node)) setPanel(null);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setPanel(null);
      opener.current?.focus();
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [panel]);

  return (
    <header ref={root} className={`sticky top-0 z-30 border-b transition-[background-color,border-color,color] duration-300 ${dark ? `on-dark text-porcelain ${scene === "top" ? "border-transparent" : "border-white/15 bg-night"}` : "border-hairline bg-porcelain"}`}>
      <div className={`page ${path === "/" ? "2xl:max-w-none 2xl:px-[4vw]" : ""} flex h-14 items-center lg:grid lg:h-[4.5rem] lg:grid-cols-[1fr_auto_1fr]`}>
        <MobileMenu {...props} />
        <div className="max-lg:ml-1"><Wordmark /></div>
        <nav aria-label="Main" className="hidden gap-9 lg:flex">
          <button type="button" aria-expanded={panel === "discover"} aria-controls="discover-panel" onClick={(event) => toggle("discover", event.currentTarget)} className={ITEM}>
            Discover <ChevronIcon className={`size-3.5 transition-transform ${panel === "discover" ? "rotate-180" : ""}`} />
          </button>
          <Link href="/search" aria-current={path === "/search" ? "page" : undefined} className={ITEM}>All phones</Link>
          <Link href={compareHref(compare)} aria-current={path === "/compare" ? "page" : undefined} className={ITEM}>
            Compare{compare.length > 0 && <span key={compare.length} data-testid="compare-count" className="tick tabular-nums text-forest in-[.on-dark]:text-white">{compare.length}</span>}
          </Link>
        </nav>
        <div className="ml-auto flex items-center gap-3.5 lg:gap-7">
          <button
            type="button" aria-label="Search phones" aria-expanded={panel === "search"} aria-controls="search-panel"
            onClick={(event) => toggle("search", event.currentTarget)} className="inline-flex size-11 items-center justify-center transition-colors hover:text-forest in-[.on-dark]:hover:text-white -mr-3"
          >
            {panel === "search" ? <CloseIcon /> : <SearchIcon />}
          </button>
          <button type="button" aria-label="Ask Shoppie" onClick={() => askShoppie()} className={ITEM}><span><span className="max-lg:hidden">Ask </span>Shoppie</span></button>
          <Link href="/cart" aria-label={`Cart, ${count} ${count === 1 ? "item" : "items"}`} aria-current={path === "/cart" ? "page" : undefined} className={ITEM}>
            Cart
            <span key={count} data-testid="cart-count" className={`min-w-[1ch] tabular-nums ${count ? "tick text-forest in-[.on-dark]:text-white" : "text-charcoal in-[.on-dark]:text-porcelain/80"}`}>{count}</span>
          </Link>
        </div>
      </div>
      {panel === "discover" && (
        <div id="discover-panel" className="drop-in absolute inset-x-0 top-full max-h-[calc(100dvh-7rem)] overflow-y-auto border-y border-hairline bg-porcelain">
          <nav aria-label="Discover" className="page grid gap-x-16 gap-y-8 pb-14 pt-9 lg:grid-cols-3"><ShopLinks {...props} onChoose={close} /></nav>
        </div>
      )}
      {panel === "search" && (
        <div id="search-panel" className="drop-in absolute inset-x-0 top-full border-y border-hairline bg-porcelain">
          <div className="page pb-5 pt-6 lg:pb-8 lg:pt-9">
            <div className="mx-auto max-w-3xl">
              <SearchField id="site-search" initial={current()} autoFocus onSearch={close} />
              <div className="mt-2"><SearchShortcuts onChoose={close} /></div>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
