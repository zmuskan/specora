"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { MessagePanel } from "@/components/common/message-panel";
import { api, ApiError } from "@/lib/api";
import type { CheckoutPreview } from "@/types/api";

export function CheckoutView() {
  const [preview, setPreview] = useState<CheckoutPreview | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  const reload = useCallback(
    () =>
      api.checkoutPreview().then(
        (next) => { setPreview(next); setProblem(null); },
        (error: unknown) => setProblem(error instanceof ApiError ? error.message : "The preview could not be loaded."),
      ),
    [],
  );
  useEffect(() => { void reload(); }, [reload]);

  if (problem) {
    return (
      <MessagePanel title="Nothing to preview" actions={<><button type="button" className="button-quiet" onClick={() => void reload()}>Try again</button><Link href="/search" className="button-primary">Browse phones</Link></>}>
        {problem}
      </MessagePanel>
    );
  }
  if (!preview) return <div role="status" aria-label="Loading the preview" className="h-48 animate-pulse border border-line bg-card" />;

  const included = preview.cart.items.filter((line) => line.purchasable);
  const left = preview.cart.items.filter((line) => !line.purchasable);
  return (
    <div className="max-w-2xl">
      <p className="bg-label px-5 py-4 font-semibold">{preview.notice}</p>
      <div className="border border-t-0 border-line bg-card p-5 sm:p-6">
        <h2 className="text-lg font-bold">What an order would include</h2>
        <table className="mt-3 w-full text-left">
          <tbody>
            {included.map((line) => (
              <tr key={line.id} className="border-b border-line">
                <th scope="row" className="py-3 pr-3 font-normal">{line.product.title} <span className="text-muted">× {line.quantity}</span></th>
                <td className="py-3 text-right font-semibold tabular-nums">{line.line_total_display}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr><th scope="row" className="pt-4 text-lg">Subtotal</th><td className="pt-4 text-right"><span className="shelf-label text-2xl">{preview.cart.subtotal_display}</span></td></tr>
          </tfoot>
        </table>
        {left.length > 0 && <p className="mt-4 text-sm text-alert">Left out: {left.map((line) => `${line.product.title} (${line.problem})`).join(" ")}</p>}
        <p className="mt-5 text-sm text-muted">A real shop would ask for an address and payment here. This one has no payment service or seller connected, so the preview ends here.</p>
        <Link href="/cart" className="button-quiet mt-5">Back to cart</Link>
      </div>
    </div>
  );
}
