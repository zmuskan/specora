import { describe, expect, it, vi } from "vitest";

import { api, failure, readResponse } from "@/lib/api";
import { EMPTY_STATE, searchHref, stateKey } from "@/lib/search-state";

import { cart, json } from "./data";

describe("replies from the API", () => {
  it("accepts a reply with everything a page needs", async () => {
    expect(await readResponse(json(cart(2)), "/cart")).toMatchObject({ item_count: 2 });
  });

  it.each([
    ["a missing list", { item_count: 1 }],
    ["the wrong kind of value", { items: "none", item_count: 1 }],
    ["something else entirely", []],
  ])("refuses %s and does not pass it on", async (_, body) => {
    await expect(readResponse(json(body), "/cart")).rejects.toMatchObject({ code: "unreadable", status: 502 });
  });

  it("keeps the API's own message for a refusal, and hides anything that is not JSON", async () => {
    await expect(readResponse(json({ error: "quantity_limit", message: "Up to 10." }, 409), "/cart")).rejects.toMatchObject({ status: 409, message: "Up to 10." });
    const crash = new Response("Traceback: secret", { status: 500 });
    await expect(readResponse(crash, "/cart")).rejects.toMatchObject({ message: expect.not.stringContaining("secret") });
  });

  it("tells slow, stopped and unreachable apart", () => {
    expect(failure(new DOMException("", "TimeoutError"), "x").code).toBe("timeout");
    expect(failure(new DOMException("", "AbortError"), "x").code).toBe("cancelled");
    expect(failure(new TypeError("fetch failed"), "Offline.").message).toBe("Offline.");
  });

  it("always sends Shoppie the requirements and the products on the page", async () => {
    const fetch = vi.fn<typeof globalThis.fetch>(async () => json({ reply: {}, state: {}, products: [] }));
    vi.stubGlobal("fetch", fetch);
    await api.chat("hello", EMPTY_STATE, ["A"]);
    expect(JSON.parse(String(fetch.mock.lastCall![1]?.body))).toEqual({ message: "hello", state: EMPTY_STATE, focus: ["A"] });
  });
});

describe("the shopper's sentence", () => {
  it("travels with the filters but does not make a different search", () => {
    const state = { ...EMPTY_STATE, sort_by: "price_low" as const, last_results: ["A"] };
    expect(new URLSearchParams(searchHref(state, "cheap phone").split("?")[1]).get("asked")).toBe("cheap phone");
    expect(stateKey(state)).toBe(stateKey({ ...state, last_results: [] }));
  });
});
