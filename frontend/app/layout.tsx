import "@fontsource-variable/archivo/wdth.css";
import "./globals.css";

import type { Metadata } from "next";
import type { ReactNode } from "react";

import { Shoppie } from "@/components/assistant/shoppie";
import { CompareTray } from "@/components/comparison/compare-tray";
import { Notice } from "@/components/common/notice";
import { Footer } from "@/components/layout/footer";
import { Header } from "@/components/layout/header";
import { ShopProvider } from "@/hooks/use-shop";
import { load } from "@/lib/server-api";

export const metadata: Metadata = {
  title: { default: "Specora: find the phone that fits", template: "%s | Specora" },
  description: "Describe the phone you need, see which ones qualify, and compare them on listed facts.",
};

export const dynamic = "force-dynamic";

export default async function RootLayout({ children }: { children: ReactNode }) {
  const catalogue = await load("/catalogue").catch(() => null);
  return (
    <html lang="en-IN">
      <body className="flex min-h-dvh flex-col">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-label focus:p-3">
          Skip to content
        </a>
        <ShopProvider>
          <Header />
          {catalogue?.is_test_data && (
            <p className="bg-label px-4 py-2 text-center text-sm font-semibold">
              Test data. These phones are made up for checking the site and cannot be bought.
            </p>
          )}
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
