"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { SearchBox } from "@/components/search/search-box";
import { useShop } from "@/hooks/use-shop";

const LINKS = [
  { href: "/search", label: "All phones" },
  { href: "/compare", label: "Compare" },
];

export function Header({ children }: { children?: ReactNode }) {
  const path = usePathname();
  const { cart, setAssistantOpen } = useShop();
  const count = cart?.item_count ?? 0;
  return (
    <header className="relative z-30 border-b border-line bg-card lg:sticky lg:top-0">
      <div className="page flex flex-wrap items-center gap-x-5 gap-y-2 py-2.5 lg:flex-nowrap">
        <Link href="/" className="flex min-h-11 items-center text-2xl font-extrabold tracking-tight [font-stretch:80%]">
          Specora
        </Link>
        <nav aria-label="Main" className={`ml-auto flex items-center lg:order-3 ${path === "/" ? "" : "lg:ml-0"}`}>
          {LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              aria-current={path === link.href ? "page" : undefined}
              className="inline-flex min-h-11 items-center whitespace-nowrap px-2.5 text-sm font-semibold hover:text-brand aria-[current]:text-brand aria-[current]:underline aria-[current]:decoration-2 aria-[current]:underline-offset-8 sm:px-3"
            >
              {link.label}
            </Link>
          ))}
          <button
            type="button"
            onClick={() => setAssistantOpen(true)}
            className="hidden min-h-11 whitespace-nowrap px-3 text-sm font-semibold hover:text-brand sm:inline-flex sm:items-center"
          >
            Ask Shoppie
          </button>
          <Link
            href="/cart"
            aria-label={`Cart, ${count} ${count === 1 ? "item" : "items"}`}
            className="inline-flex min-h-11 items-center gap-1.5 whitespace-nowrap pl-2.5 text-sm font-semibold hover:text-brand sm:pl-3"
          >
            Cart
            <span data-testid="cart-count" className="min-w-6 rounded-sm bg-tint px-1.5 py-0.5 text-center tabular-nums text-brand-dark">
              {count}
            </span>
          </Link>
        </nav>
        {path !== "/" && (
          <div className="w-full lg:order-2 lg:flex-1">
            <SearchBox compact />
          </div>
        )}
      </div>
      {children}
    </header>
  );
}
