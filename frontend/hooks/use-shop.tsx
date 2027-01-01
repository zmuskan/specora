"use client";

import {
  createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, useSyncExternalStore,
  type ReactNode, type RefObject,
} from "react";

import { api, ApiError } from "@/lib/api";
import type { Cart, ShoppingState } from "@/types/api";

export const MAX_COMPARE = 3;
const COMPARE_KEY = "specora-compare";
const COMPARE_EVENT = "specora-compare-change";

export type CompareItem = { id: string; title: string };

type Shop = {
  cart: Cart | null;
  cartError: string | null;
  reloadCart: () => Promise<void>;
  setCart: (cart: Cart) => void;
  /** Resolves to whether the phone was added. */
  addToCart: (id: string, title: string) => Promise<boolean>;
  compare: CompareItem[];
  toggleCompare: (item: CompareItem) => void;
  clearCompare: () => void;
  notice: string | null;
  say: (message: string) => void;
  assistantOpen: boolean;
  setAssistantOpen: (open: boolean) => void;
  /** Opens Shoppie, with a first question if one is given. */
  askShoppie: (question?: string) => void;
  /** Where the assistant puts its own ask function for `askShoppie` to call. */
  askerRef: RefObject<((question: string) => void) | null>;
  /** The filters on the page now, so Shoppie changes those and not older ones. */
  pageState: ShoppingState | null;
  setPageState: (state: ShoppingState | null) => void;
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

export function ShopProvider({ children }: { children: ReactNode }) {
  const [cart, setCart] = useState<Cart | null>(null);
  const [cartError, setCartError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [pageState, setPageState] = useState<ShoppingState | null>(null);
  const askerRef = useRef<((question: string) => void) | null>(null);
  const stored = useSyncExternalStore(subscribe, readStored, () => "[]");
  const compare = useMemo(() => parseCompare(stored), [stored]);

  const reloadCart = useCallback(
    () =>
      api.cart().then(
        (next) => {
          setCart(next);
          setCartError(null);
        },
        (error: unknown) => setCartError(error instanceof ApiError ? error.message : "The cart could not be loaded."),
      ),
    [],
  );

  useEffect(() => {
    void reloadCart();
  }, [reloadCart]);

  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(null), 4000);
    return () => clearTimeout(timer);
  }, [notice]);

  const addToCart = useCallback(async (id: string, title: string) => {
    try {
      setCart(await api.addToCart(id));
      setNotice(`${title} is in your cart.`);
      return true;
    } catch (error) {
      setNotice(error instanceof ApiError ? error.message : "That didn't work. Please try again.");
      return false;
    }
  }, []);

  const toggleCompare = useCallback((item: CompareItem) => {
    const items = parseCompare(readStored());
    if (items.some((i) => i.id === item.id)) saveCompare(items.filter((i) => i.id !== item.id));
    else if (items.length >= MAX_COMPARE) setNotice(`You can compare ${MAX_COMPARE} phones at a time. Remove one first.`);
    else saveCompare([...items, item]);
  }, []);

  const clearCompare = useCallback(() => saveCompare([]), []);

  const askShoppie = useCallback((question?: string) => {
    setAssistantOpen(true);
    if (question) askerRef.current?.(question);
  }, []);

  const value = useMemo<Shop>(
    () => ({
      cart, cartError, reloadCart, setCart, addToCart, compare, toggleCompare, clearCompare, notice,
      say: setNotice, assistantOpen, setAssistantOpen, askShoppie, askerRef, pageState, setPageState,
    }),
    [cart, cartError, reloadCart, addToCart, compare, toggleCompare, clearCompare, notice, assistantOpen, askShoppie, pageState],
  );
  return <ShopContext.Provider value={value}>{children}</ShopContext.Provider>;
}
