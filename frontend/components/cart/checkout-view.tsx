"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { MessagePanel } from "@/components/common/message-panel";
import { Price } from "@/components/products/price";
import { ProductImage } from "@/components/products/product-image";
import { api, ApiError } from "@/lib/api";
import type { CheckoutPreview } from "@/types/api";

export function CheckoutView() {
  const [preview, setPreview] = useState<CheckoutPreview | null>(null);
  const [problem, setProblem] = useState<{ empty: boolean; message: string } | null>(null);

  const reload = useCallback(
    () =>
      api.checkoutPreview().then(
        (next) => { setPreview(next); setProblem(null); },
        (error: unknown) => setProblem({
          empty: error instanceof ApiError && error.status >= 400 && error.status < 500 && error.status !== 429,
          message: error instanceof ApiError ? error.message : "The preview could not be loaded.",
        }),
      ),
    [],
  );
  useEffect(() => { void reload(); }, [reload]);

  if (problem) {
    return (
      <MessagePanel title={problem.empty ? "Nothing to preview" : "We couldn't load the preview"}
        actions={
          problem.empty
            ? <Link href="/search" className="button-primary">Browse products</Link>
            : <><button type="button" className="button-primary" onClick={() => void reload()}>Try again</button><Link href="/cart" className="button-quiet">Back to cart</Link></>
        }>
        {problem.message}
      </MessagePanel>
    );
  }
  if (!preview) return <div role="status" aria-label="Loading the preview" className="skeleton h-64" />;

  const included = preview.cart.items.filter((line) => line.purchasable);
  const left = preview.cart.items.filter((line) => !line.purchasable);
  return (
    <div className="grid items-start gap-x-16 gap-y-10 lg:grid-cols-12">
      <aside aria-label="About this preview" className="lg:col-span-5 lg:max-w-sm">
        <p className="font-serif text-2xl leading-snug tracking-[-0.01em]">{preview.notice}</p>
        <p className="mt-4 text-charcoal">A working shop would ask for an address and payment here. This one has no seller or payment service behind it, so the preview ends with the total.</p>
        <Link href="/cart" className="button-quiet mt-7">Back to cart</Link>
      </aside>
      <section aria-labelledby="order-summary" className="border-t border-ink/70 pt-5 lg:col-span-7">
        <h2 id="order-summary" className="font-semibold">What an order would include</h2>
        <table className="mt-3 w-full text-left">
          <tbody>
            {included.map((line) => (
              <tr key={line.id} className="border-b border-hairline">
                <td className="w-16 py-4 sm:w-20"><div className="aspect-[4/5] bg-paper"><ProductImage product={line.product} sizes="5rem" decorative /></div></td>
                <th scope="row" className="px-4 font-medium sm:px-6">{line.product.title} <span className="font-normal tabular-nums text-charcoal">× {line.quantity}</span></th>
                <td className="text-right"><Price value={line.line_total_display} /></td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr><th scope="row" colSpan={2} className="pt-6 font-normal text-charcoal">Subtotal</th><td className="pt-6 text-right"><Price value={preview.cart.subtotal_display} size="page" /></td></tr>
          </tfoot>
        </table>
        {left.length > 0 && <p className="mt-5 text-sm text-alert">Left out: {left.map((line) => `${line.product.title} (${line.problem})`).join(" ")}</p>}
      </section>
    </div>
  );
}
