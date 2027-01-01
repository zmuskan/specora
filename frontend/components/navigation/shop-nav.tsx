"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { brandKey } from "@/lib/brand";
import { brandHref, categoryHref } from "@/lib/search-state";
import type { Brand, Category } from "@/types/api";

function BrandMenu({ brands }: { brands: Brand[] }) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const outside = (event: Event) => {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setOpen(false);
      button.current?.focus();
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  return (
    <div ref={root} className="shrink-0">
      <button
        ref={button}
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="inline-flex min-h-11 items-center gap-1.5 pr-4 text-sm font-semibold hover:text-brand"
      >
        Brands <span aria-hidden="true" className={`text-xs transition-transform ${open ? "rotate-180" : ""}`}>▾</span>
      </button>
      {open && (
        <div className="absolute inset-x-0 top-full z-40 max-h-[70dvh] overflow-y-auto border-y border-line bg-card shadow-lg">
          <ul aria-label="Brands" className="page grid grid-cols-2 gap-2 py-5 sm:grid-cols-3 lg:grid-cols-5">
            {brands.map((brand) => (
              <li key={brand.name}>
                <Link
                  href={brandHref(brand.name)}
                  onClick={() => setOpen(false)}
                  data-brand={brandKey(brand.name)}
                  className="flex min-h-14 items-center justify-between gap-2 px-4 font-bold hover:underline"
                >
                  {brand.name}
                  <span className="text-sm font-medium tabular-nums">{brand.count}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

/** Ways into the catalogue. Every entry comes from the data, so none leads to an empty shelf. */
export function ShopNav({ brands, categories }: { brands: Brand[]; categories: Category[] }) {
  const path = usePathname();
  const query = useSearchParams().toString();
  if (brands.length === 0) return null;
  return (
    <nav aria-label="Shop by" className="relative border-t border-line">
      <div className="page flex items-center">
        <BrandMenu brands={brands} />
        <ul className="flex min-w-0 flex-1 overflow-x-auto border-l border-line pl-1 [scrollbar-width:none]">
          {categories.map((category) => {
            const href = categoryHref(category);
            return (
              <li key={category.key} className="shrink-0">
                <Link
                  href={href}
                  aria-current={`${path}?${query}` === href ? "page" : undefined}
                  className="inline-flex min-h-11 items-center px-3 text-sm -outline-offset-2 hover:text-brand aria-[current]:font-semibold aria-[current]:text-brand"
                >
                  {category.title}
                </Link>
              </li>
            );
          })}
        </ul>
      </div>
    </nav>
  );
}
