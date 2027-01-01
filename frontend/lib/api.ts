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

/** Turn any response into data or an ApiError with a message that is safe to show. */
export async function readResponse<T>(response: Response): Promise<T> {
  const body: unknown = await response.json().catch(() => null);
  if (response.ok && body !== null) return body as T;
  const error = (body ?? {}) as { error?: string; message?: string };
  throw new ApiError(response.status, error.error ?? "unavailable", error.message ?? UNAVAILABLE);
}

async function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { "content-type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(20_000),
    });
  } catch {
    throw new ApiError(0, "network", "We couldn't reach the shop. Check your connection and try again.");
  }
  return readResponse<T>(response);
}

/** Calls made in the browser. They go through this site, so the API address stays private. */
export const api = {
  cart: () => send<Cart>("GET", "/cart"),
  addToCart: (productId: string) =>
    send<Cart>("POST", "/cart/items", { product_id: productId, quantity: 1 }),
  setQuantity: (itemId: number, quantity: number) =>
    send<Cart>("PATCH", `/cart/items/${itemId}`, { quantity }),
  removeFromCart: (itemId: number) => send<Cart>("DELETE", `/cart/items/${itemId}`),
  checkoutPreview: () => send<CheckoutPreview>("POST", "/checkout/preview"),
  chat: (message: string, state: ShoppingState | null) =>
    send<ChatResponse>("POST", "/chat", state ? { message, state } : { message }),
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
