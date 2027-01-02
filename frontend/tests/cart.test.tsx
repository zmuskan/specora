import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Shoppie } from "@/components/assistant/shoppie";
import { OpenShoppie } from "@/components/assistant/open-shoppie";
import { CartView } from "@/components/cart/cart-view";
import { CheckoutView } from "@/components/cart/checkout-view";
import { AddToCart } from "@/components/products/product-actions";
import { Notice } from "@/components/common/notice";
import { ShopProvider } from "@/hooks/use-shop";

import { cart, emptyCart, json, phone } from "./data";

const show = (ui: React.ReactNode) => render(<ShopProvider>{ui}<Notice /></ShopProvider>);

describe("cart", () => {
  it("shows a loading state, then the empty cart", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json(emptyCart)));
    show(<CartView />);
    expect(screen.getByRole("status", { name: "Loading your cart" })).toBeInTheDocument();
    expect(await screen.findByText("Your cart is empty")).toBeInTheDocument();
  });

  it("uses the server's totals after a quantity change", async () => {
    const fetch = vi.fn(async (_url: string, init?: RequestInit) => json(cart(init?.method === "PATCH" ? 2 : 1)));
    vi.stubGlobal("fetch", fetch);
    show(<CartView />);
    await userEvent.click(await screen.findByRole("button", { name: "One more" }));
    expect(await screen.findByTestId("subtotal")).toHaveTextContent("₹25,998");
    const [url, init] = fetch.mock.lastCall!;
    expect(url).toBe("/api/cart/items/7");
    expect(init?.body).toBe('{"quantity":2}');
  });

  it("offers a retry when the shop cannot be reached", async () => {
    const fetch = vi.fn().mockRejectedValueOnce(new TypeError("down")).mockResolvedValue(json(emptyCart));
    vi.stubGlobal("fetch", fetch);
    show(<CartView />);
    expect(await screen.findByText("We couldn't load your cart")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Your cart is empty")).toBeInTheDocument();
  });
});

describe("two cart requests at once", () => {
  it("keeps the newer answer when the older one arrives last", async () => {
    let releaseFirst = () => {};
    const first = new Promise<Response>((resolve) => { releaseFirst = () => resolve(json(emptyCart)); });
    vi.stubGlobal("fetch", vi.fn((_url: string, init?: RequestInit) => (init?.method === "POST" ? Promise.resolve(json(cart(1))) : first)));
    show(<><AddToCart product={phone()} /><CartView /></>);
    await userEvent.click(screen.getByRole("button", { name: "Add Alder Lite 4G to cart" }));
    expect(await screen.findByTestId("subtotal")).toHaveTextContent("₹12,999");
    await act(async () => releaseFirst());
    expect(screen.getByTestId("subtotal")).toHaveTextContent("₹12,999");
  });
});

describe("checkout", () => {
  it("shows the notice that nothing is ordered, and no way to pay", async () => {
    vi.stubGlobal("fetch", vi.fn(async (url: string) =>
      json(url.endsWith("preview") ? { cart: cart(), notice: "Preview only. No order is placed." } : cart())));
    show(<CheckoutView />);
    expect(await screen.findByText("Preview only. No order is placed.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /pay|order|buy/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  });
});

describe("Shoppie", () => {
  it("shows a safe message when the service fails and keeps the chat usable", async () => {
    vi.stubGlobal("fetch", vi.fn(async (url: string) =>
      url.endsWith("/chat") ? new Response("<html>boom</html>", { status: 502 }) : json(emptyCart)));
    show(<><OpenShoppie /><Shoppie /></>);
    await userEvent.click(screen.getAllByRole("button", { name: "Ask Shoppie" })[0]!);
    await userEvent.type(screen.getByRole("textbox"), "5G phone{Enter}");
    expect(await screen.findByText(/temporarily unavailable/)).toBeInTheDocument();
    expect(screen.queryByText(/boom/)).not.toBeInTheDocument();
    expect(screen.getByRole("textbox")).toBeEnabled();
  });
});
