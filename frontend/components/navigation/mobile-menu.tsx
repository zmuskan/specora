"use client";

import Link from "next/link";
import { useState } from "react";

import { Drawer } from "@/components/common/drawer";
import { MenuIcon } from "@/components/common/icons";
import { useShop } from "@/hooks/use-shop";
import { compareHref } from "@/lib/compare";

import { ShopLinks, type ShopLinksData } from "./shop-links";

export function MobileMenu(props: ShopLinksData) {
  const { askShoppie, compare } = useShop();
  const [open, setOpen] = useState(false);
  const pages = [
    { href: "/", label: "Home" }, { href: "/search", label: "All phones" },
    { href: compareHref(compare), label: compare.length ? `Compare (${compare.length})` : "Compare" },
  ];
  const close = () => setOpen(false);
  const large = "flex min-h-13 w-full items-center text-left font-serif text-[1.75rem] leading-tight tracking-[-0.01em] hover:text-forest";
  return (
    <>
      <button type="button" aria-label="Menu" aria-haspopup="dialog" onClick={() => setOpen(true)} className="-ml-2.5 inline-flex size-11 items-center justify-center lg:hidden">
        <MenuIcon />
      </button>
      <Drawer open={open} onClose={close} side="left" label="Menu">
        <nav aria-label="Menu">
          <ul>
            {pages.map((page) => <li key={page.label}><Link href={page.href} onClick={close} className={large}>{page.label}</Link></li>)}
            <li><button type="button" onClick={() => { close(); askShoppie(); }} className={large}>Ask Shoppie</button></li>
          </ul>
          <div className="mt-8 grid gap-8"><ShopLinks {...props} onChoose={close} /></div>
        </nav>
      </Drawer>
    </>
  );
}
