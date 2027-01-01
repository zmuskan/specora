"use client";

import {
  createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, useSyncExternalStore,
  type ReactNode, type RefObject,
} from "react";

import { api, ApiError } from "@/lib/api";
import type { Pictured } from "@/lib/pictured";
import { EMPTY_STATE } from "@/lib/search-state";
import type { Cart, ShoppingState } from "@/types/api";

export const MAX_COMPARE = 3;
const COMPARE_KEY = "specora-compare";
const COMPARE_EVENT = "specora-compare-change";

const SHOPPING_KEY = "specora-shopping";

export type CompareItem = Pictured;

/** Only what the tray shows, so a stored list stays small. */
export const toCompareItem = ({ id, title, category, image_url }: CompareItem): CompareItem => ({ id, title, category, image_url });

/** What the shopper is looking for, as the results page last had it. Shared with Shoppie. */
export type Shopping = { state: ShoppingState; labels: string[]; total: number; asked?: string | null };

type Shop = {
  cart: Cart | null;
  cartError: string | null;
  reloadCart: () => Promise<void>;
  /** Runs a cart request and shows its result everywhere. Rejects if it fails. */
  changeCart: (request: () => Promise<Cart>) => Promise<void>;
  /** Resolves to whether the product was added. */
  addToCart: (id: string, title: string) => Promise<boolean>;
  compare: CompareItem[];
  toggleCompare: (item: CompareItem) => void;
  /** Replaces the list, for a comparison opened from a link. */
  setCompare: (items: CompareItem[]) => void;
  notice: string | null;
  say: (message: string) => void;
  assistantOpen: boolean;
  setAssistantOpen: (open: boolean) => void;
  /** Opens Shoppie, with a first question if one is given. `fresh` sets earlier requirements aside. */
  askShoppie: (question?: string, fresh?: boolean) => void;
  /** Where the assistant puts its own ask function for `askShoppie` to call. */
  askerRef: RefObject<((question: string, fresh?: boolean) => void) | null>;
  /** Null until the first search. Kept for this tab, so it survives other pages and a reload. */
  shopping: Shopping | null;
  setShopping: (shopping: Shopping | null) => void;
  /** Makes one product the subject, without changing the requirements. */
  lookAt: (id: string) => void;
};

const ShopContext = createContext<Shop | null>(null);

export function useShop(): Shop {
  const shop = useContext(ShopContext);
  if (!shop) throw new Error("useShop must be used inside ShopProvider");
  return shop;
}

function subscribe(listener: () => void) {
  window.addEventListener("storage", listener);
  window.addEventListener(COMPARE_EVENT, listener);
  return () => {
    window.removeEventListener("storage", listener);
    window.removeEventListener(COMPARE_EVENT, listener);
  };
}

function readStored(): string {
  try {
    return window.localStorage.getItem(COMPARE_KEY) ?? "[]";
  } catch {
    return "[]"; // storage is blocked
  }
}

function parseCompare(stored: string): CompareItem[] {
  try {
    const value: unknown = JSON.parse(stored);
    if (!Array.isArray(value)) return [];
    return value
      .filter((v): v is CompareItem => typeof v?.id === "string" && typeof v?.title === "string")
      .slice(0, MAX_COMPARE);
  } catch {
    return [];
  }
}

function saveCompare(items: CompareItem[]) {
  try {
    window.localStorage.setItem(COMPARE_KEY, JSON.stringify(items));
  } catch {
    // Without storage the choice cannot be kept. Nothing else depends on it.
  }
  window.dispatchEvent(new Event(COMPARE_EVENT));
}

function readShopping(): Shopping | null {
  if (typeof window === "undefined") return null;
  try {
    const value = JSON.parse(window.sessionStorage.getItem(SHOPPING_KEY) ?? "null") as Shopping | null;
    return value?.state?.constraints && Array.isArray(value.labels) ? value : null;
  } catch {
    return null;
  }
}

function storeShopping(shopping: Shopping | null) {
  try {
    window.sessionStorage.setItem(SHOPPING_KEY, JSON.stringify(shopping));
  } catch {
    // Without storage it lasts until the page is reloaded.
  }
}

export function ShopProvider({ children }: { children: ReactNode }) {
  const [cart, setCart] = useState<Cart | null>(null);
  const [cartError, setCartError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [assistantOpen, setAssistantOpen] = useState(false);
  // Nothing rendered on the server uses this, so reading it at once causes no mismatch.
  const [shopping, setShoppingState] = useState<Shopping | null>(readShopping);
  const requests = useRef({ sent: 0, shown: 0 });
  const askerRef = useRef<((question: string, fresh?: boolean) => void) | null>(null);
  const stored = useSyncExternalStore(subscribe, readStored, () => "[]");
  const compare = useMemo(() => parseCompare(stored), [stored]);

  /** Every cart answer comes through here. One that arrives after a newer one is ignored. */
  const changeCart = useCallback(async (request: () => Promise<Cart>) => {
    const order = ++requests.current.sent;
    const next = await request();
    if (order < requests.current.shown) return;
    requests.current.shown = order;
    setCart(next);
    setCartError(null);
  }, []);

  const reloadCart = useCallback(
    () =>
      changeCart(api.cart).catch((error: unknown) =>
        setCartError(error instanceof ApiError ? error.message : "The cart could not be loaded.")),
    [changeCart],
  );

  // Again when the shopper comes back to this tab, in case another one changed the cart.
  useEffect(() => {
    void reloadCart();
    const back = () => document.visibilityState === "visible" && void reloadCart();
    document.addEventListener("visibilitychange", back);
    return () => document.removeEventListener("visibilitychange", back);
  }, [reloadCart]);

  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(null), 4000);
    return () => clearTimeout(timer);
  }, [notice]);

  const addToCart = useCallback(async (id: string, title: string) => {
    try {
      await changeCart(() => api.addToCart(id));
      setNotice(`${title} is in your cart.`);
      return true;
    } catch (error) {
      setNotice(error instanceof ApiError ? error.message : "That didn't work. Please try again.");
      return false;
    }
  }, [changeCart]);

  const toggleCompare = useCallback((item: CompareItem) => {
    const items = parseCompare(readStored());
    if (items.some((i) => i.id === item.id)) saveCompare(items.filter((i) => i.id !== item.id));
    else if (items.length >= MAX_COMPARE) setNotice(`You can compare ${MAX_COMPARE} products at a time. Remove one first.`);
    else saveCompare([...items, item]);
  }, []);

  const setCompare = useCallback((items: CompareItem[]) => saveCompare(items.slice(0, MAX_COMPARE)), []);

  const setShopping = useCallback((next: Shopping | null) => {
    setShoppingState(next);
    storeShopping(next);
  }, []);

  const lookAt = useCallback((id: string) => {
    setShoppingState((now) => {
      const next = now ?? { state: EMPTY_STATE, labels: [], total: 0 };
      return { ...next, state: { ...next.state, last_results: [id] } };
    });
  }, []);

  const askShoppie = useCallback((question?: string, fresh?: boolean) => {
    setAssistantOpen(true);
    if (question) askerRef.current?.(question, fresh);
  }, []);

  const value = useMemo<Shop>(
    () => ({
      cart, cartError, reloadCart, changeCart, addToCart, compare, toggleCompare, setCompare, notice,
      say: setNotice, assistantOpen, setAssistantOpen, askShoppie, askerRef, shopping, setShopping, lookAt,
    }),
    [cart, cartError, reloadCart, changeCart, addToCart, compare, toggleCompare, setCompare, notice, assistantOpen, askShoppie, shopping, setShopping, lookAt],
  );
  return <ShopContext.Provider value={value}>{children}</ShopContext.Provider>;
}
