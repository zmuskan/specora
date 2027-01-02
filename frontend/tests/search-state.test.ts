import { describe, expect, it } from "vitest";

import { activeChips, EMPTY_STATE, readSearchParams, stateToParams, withAttribute, withConstraint } from "@/lib/search-state";
import type { FilterStep } from "@/types/api";

const state = {
  ...withConstraint(withConstraint(EMPTY_STATE, "max_price", 30000), "brands_include", ["Alder", "Birch"]),
  preferences: ["battery" as const],
};

describe("search state in the address", () => {
  it("writes each active value and turns interpretation off", () => {
    const params = stateToParams(state);
    expect(params.get("interpret")).toBe("false");
    expect(params.get("max_price")).toBe("30000");
    expect(params.getAll("brands_include")).toEqual(["Alder", "Birch"]);
    expect(params.has("min_ram_gb")).toBe(false);
  });

  it("keeps an explicit false, which is not the same as no requirement", () => {
    expect(stateToParams(withConstraint(EMPTY_STATE, "supports_nfc", false)).get("supports_nfc")).toBe("false");
  });

  it("drops unknown and empty parameters from a hand-edited link", () => {
    const params = readSearchParams({ q: "phone", utm_source: "x", min_ram_gb: "", brands_include: ["A", "B"] });
    expect(params.toString()).toBe("q=phone&brands_include=A&brands_include=B");
  });

  it("reads back every part of a state it can write", () => {
    const full = { ...withAttribute(withConstraint(EMPTY_STATE, "kinds", ["desk"]), "colour", "Black"), kind_words: "computer table", search_text: "oak", preferences: ["battery" as const], sort_by: "price_low" as const };
    const written = stateToParams(full);
    const raw = Object.fromEntries([...new Set(written.keys())].map((key) => [key, written.getAll(key)]));
    expect([...readSearchParams(raw)].sort()).toEqual([...written].sort());
  });

  it("removes one category fact without touching the others", () => {
    const desk = withAttribute(withAttribute(EMPTY_STATE, "width_cm", "<=120"), "colour", "Black");
    const [width] = activeChips(desk, [{ key: "width_cm", label: "Width: up to 120 cm" } as FilterStep]);
    expect(new URLSearchParams(width!.href.split("?")[1]).getAll("attributes")).toEqual(["colour:Black"]);
  });

  it("removes only the chosen filter when a chip is pressed", () => {
    const step = { key: "max_price", label: "Up to ₹30,000" } as FilterStep;
    const [price, battery] = activeChips(state, [step]);
    expect(price!.href).not.toContain("max_price");
    expect(price!.href).toContain("brands_include=Alder");
    expect(price!.href).toContain("preferences=battery");
    expect(battery!.label).toBe("Prefers: Battery");
    expect(battery!.href).toContain("max_price=30000");
    expect(battery!.href).not.toContain("preferences");
  });
});
