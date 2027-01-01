import "./globals.css";

import type { Metadata } from "next";
import type { ReactNode } from "react";

import { Shoppie } from "@/components/assistant/shoppie";
import { CompareTray } from "@/components/comparison/compare-tray";
import { Notice } from "@/components/common/notice";
import { DemoNotice } from "@/components/layout/demo-notice";
import { Footer } from "@/components/layout/footer";
import { Header } from "@/components/layout/header";
import { PageFrame } from "@/components/layout/page-frame";
import { ShopProvider } from "@/hooks/use-shop";
import { fontVariables } from "@/lib/fonts";
import { load } from "@/lib/server-api";

export const metadata: Metadata = {
  title: { default: "Specora: a phone that feels right", template: "%s | Specora" },
  description: "Tell us what matters. Explore the details. Find the phone that fits.",
};

export const dynamic = "force-dynamic";

export default async function RootLayout({ children }: { children: ReactNode }) {
  const [catalogue, filters, categories] = await Promise.all([
    load("/catalogue").catch(() => null),
    load("/filters").catch(() => null),
    load("/categories").catch(() => []),
  ]);
  return (
    <html lang="en-IN" className={fontVariables}>
      <body>
        <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:bg-ink focus:px-4 focus:py-3 focus:text-white">
          Skip to content
        </a>
        <ShopProvider>
          <PageFrame>
            <DemoNotice catalogue={catalogue} />
            <Header brands={filters?.brands ?? []} categories={categories} />
            <main id="main" className="flex-1">{children}</main>
            <Footer catalogue={catalogue} />
            <CompareTray />
          </PageFrame>
          <Shoppie />
          <Notice />
        </ShopProvider>
      </body>
    </html>
  );
}
