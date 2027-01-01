import type {
  Cart, CatalogueInfo, Category, ChatResponse, CheckoutPreview, CompareResponse, FilterOptions,
  ProductDetail, ProductPage, SearchResponse, ShoppingState,
} from "@/types/api";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

const UNAVAILABLE = "The shop is temporarily unavailable. Please try again in a moment.";

const UNREADABLE = "The shop sent something we couldn't read. Please try again in a moment.";
const SLOW = "The shop is taking too long to answer. Please try again.";

/** What a page cannot do without. The types come from the API's schema; this catches a broken reply. */
type Shape = "list" | Record<string, "list" | "object" | "number">;
const CART: Shape = { items: "list", item_count: "number" };
const SHAPES: Record<string, Shape> = {
  "/cart": CART,
  "/checkout/preview": { cart: "object" },
  "/chat": { reply: "object", state: "object", products: "list" },
  "/catalogue": { products: "number" },
  "/categories": "list",
  "/filters": { brands: "list", facets: "list", ram_gb: "list", storage_gb: "list" },
  "/products": { items: "list", total: "number" },
  "/products/{id}": { specifications: "list", highlights: "list", related: "list" },
  "/search": { items: "list", state: "object", filters: "list", total: "number" },
  "/compare": { products: "list", rows: "list", summary: "object" },
};

const isKind = (value: unknown, kind: string) =>
  kind === "list" ? Array.isArray(value) : kind === "object" ? typeof value === "object" && value !== null : typeof value === kind;

function fits(body: unknown, shape: Shape | undefined): boolean {
  if (!shape) return true;
  if (shape === "list") return Array.isArray(body);
  return isKind(body, "object") && Object.entries(shape).every(([key, kind]) => isKind((body as Record<string, unknown>)[key], kind));
}

/** Turn any response into data or an ApiError with a message that is safe to show. */
export async function readResponse<T>(response: Response, route = ""): Promise<T> {
  const body: unknown = await response.json().catch(() => null);
  if (response.ok && body !== null) {
    if (fits(body, SHAPES[route])) return body as T;
    throw new ApiError(502, "unreadable", UNREADABLE);
  }
  const error = (body ?? {}) as { error?: string; message?: string };
  throw new ApiError(response.status, error.error ?? "unavailable", error.message ?? UNAVAILABLE);
}

/** Why a request never got an answer. */
export function failure(error: unknown, offline: string): ApiError {
  const name = error instanceof Error || error instanceof DOMException ? error.name : "";
  if (name === "AbortError") return new ApiError(0, "cancelled", "That was stopped before it finished.");
  return name === "TimeoutError" ? new ApiError(504, "timeout", SLOW) : new ApiError(503, "unavailable", offline);
}

type Options = { body?: unknown; route?: string; signal?: AbortSignal; seconds?: number };

async function send<T>(method: string, path: string, { body, route = path, signal, seconds = 20 }: Options = {}): Promise<T> {
  const limit = AbortSignal.timeout(seconds * 1000);
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { "content-type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: signal ? AbortSignal.any([signal, limit]) : limit,
    });
  } catch (error) {
    throw failure(error, "We couldn't reach the shop. Check your connection and try again.");
  }
  return readResponse<T>(response, route);
}

/** Calls made in the browser. They go through this site, so the API address stays private. */
export const api = {
  cart: () => send<Cart>("GET", "/cart"),
  addToCart: (productId: string) =>
    send<Cart>("POST", "/cart/items", { body: { product_id: productId, quantity: 1 }, route: "/cart" }),
  setQuantity: (itemId: number, quantity: number) =>
    send<Cart>("PATCH", `/cart/items/${itemId}`, { body: { quantity }, route: "/cart" }),
  removeFromCart: (itemId: number) => send<Cart>("DELETE", `/cart/items/${itemId}`, { route: "/cart" }),
  checkoutPreview: () => send<CheckoutPreview>("POST", "/checkout/preview"),
  /** `focus` is what "these two" means: the products on screen. Longer than the rest, because an optional language model may be part of the answer. */
  chat: (message: string, state: ShoppingState, focus: string[], signal?: AbortSignal) =>
    send<ChatResponse>("POST", "/chat", { body: { message, state, focus }, signal, seconds: 32 }),
};

export type ServerData = {
  "/catalogue": CatalogueInfo;
  "/categories": Category[];
  "/filters": FilterOptions;
  "/products": ProductPage;
  "/search": SearchResponse;
  "/compare": CompareResponse;
  "/products/{id}": ProductDetail;
};
