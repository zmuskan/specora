import "@fontsource-variable/archivo/wdth.css";
import "./globals.css";

import type { Metadata } from "next";
import { Suspense, type ReactNode } from "react";

import { Shoppie } from "@/components/assistant/shoppie";
import { CompareTray } from "@/components/comparison/compare-tray";
import { Notice } from "@/components/common/notice";
import { Footer } from "@/components/layout/footer";
import { Header } from "@/components/layout/header";
import { ShopNav } from "@/components/navigation/shop-nav";
import { ShopProvider } from "@/hooks/use-shop";
import { brandStyles } from "@/lib/brand";
import { load } from "@/lib/server-api";

export const metadata: Metadata = {
  title: { default: "Specora: find the phone that fits", template: "%s | Specora" },
  description: "Describe the phone you need, see which ones qualify, and compare them on listed facts.",
};

export const dynamic = "force-dynamic";

export default async function RootLayout({ children }: { children: ReactNode }) {
  const [catalogue, filters, categories] = await Promise.all([
    load("/catalogue").catch(() => null),
    load("/filters").catch(() => null),
    load("/categories").catch(() => []),
  ]);
  return (
    <html lang="en-IN">
      <head><style>{brandStyles((filters?.brands ?? []).map((brand) => brand.name))}</style></head>
      <body className="flex min-h-dvh flex-col">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-label focus:p-3">
          Skip to content
        </a>
        <ShopProvider>
          <p className="bg-ink px-4 py-2 text-center text-sm text-white">
            <strong>Demonstration shop.</strong>{" "}
            {catalogue?.is_demonstration ? "These are sample phones, not real products." : "Prices and stock are not live."}{" "}
            Nothing can be bought.
          </p>
          <Header>
            <Suspense><ShopNav brands={filters?.brands ?? []} categories={categories} /></Suspense>
          </Header>
          <main id="main" className="flex-1">{children}</main>
          <Footer catalogue={catalogue} />
          <CompareTray />
          <Shoppie />
          <Notice />
        </ShopProvider>
      </body>
    </html>
  );
}
