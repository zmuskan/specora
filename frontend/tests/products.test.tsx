import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CompareTable } from "@/components/comparison/compare-table";
import { FilterPanel } from "@/components/filters/filter-panel";
import { ProductCard } from "@/components/products/product-card";
import { ShopProvider } from "@/hooks/use-shop";
import { EMPTY_STATE, withConstraint } from "@/lib/search-state";
import type { FilterOptions } from "@/types/api";

import { comparison, emptyCart, json, phone } from "./data";
import { push } from "./setup";

beforeEach(() => vi.stubGlobal("fetch", vi.fn(async () => json(emptyCart))));
const show = (ui: React.ReactNode) => render(<ShopProvider>{ui}</ShopProvider>);

describe("product card", () => {
  it("separates a missing value from a negative one", () => {
    show(<ProductCard product={phone()} />);
    expect(screen.getByText("No 5G")).toBeInTheDocument();
    expect(screen.getByText("Not listed: NFC")).toBeInTheDocument();
    expect(screen.queryByText(/No NFC/)).not.toBeInTheDocument();
  });

  it("shows no picture when there is none, or when it fails to load", () => {
    const { rerender } = show(<ProductCard product={phone()} />);
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
    rerender(<ShopProvider><ProductCard product={phone({ image_url: "https://example.com/a.jpg" })} /></ShopProvider>);
    fireEvent.error(screen.getByRole("img"));
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });

  it("cannot be added to the cart when out of stock or without a price", () => {
    const { rerender } = show(<ProductCard product={phone({ availability: "out_of_stock" })} />);
    expect(screen.getByRole("button", { name: "Not available" })).toBeDisabled();
    rerender(<ShopProvider><ProductCard product={phone({ price: null })} /></ShopProvider>);
    expect(screen.getByRole("button", { name: "Not available" })).toBeDisabled();
  });

  it("limits comparison to three phones", async () => {
    show(<>{["A", "B", "C", "D"].map((id) => <ProductCard key={id} product={phone({ id, title: id })} />)}</>);
    for (const id of ["A", "B", "C", "D"]) await userEvent.click(screen.getByRole("button", { name: `Compare ${id}` }));
    expect(screen.getByRole("button", { name: "Compare C" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Compare D" })).toHaveAttribute("aria-pressed", "false");
  });
});

describe("comparison table", () => {
  it("shows missing values as not listed and can hide equal rows", async () => {
    show(<CompareTable data={comparison} />);
    expect(screen.getByRole("cell", { name: "Not listed" })).toBeInTheDocument();
    expect(screen.getByRole("rowheader", { name: "RAM" })).toBeInTheDocument();
    await userEvent.click(screen.getByLabelText("Show only what differs"));
    expect(screen.queryByRole("rowheader", { name: "RAM" })).not.toBeInTheDocument();
    expect(screen.getByRole("rowheader", { name: "NFC" })).toBeInTheDocument();
  });
});

describe("filters", () => {
  const options = {
    brands: [{ name: "Alder", count: 12 }], ram_gb: [4, 8], storage_gb: [128], water_ratings: ["IP67"],
    price_min: 8999, price_max: 50000,
  } as unknown as FilterOptions;

  it("adds to the filters already there", async () => {
    render(<FilterPanel state={withConstraint(EMPTY_STATE, "max_price", 30000)} options={options} />);
    await userEvent.click(screen.getByLabelText("NFC"));
    expect(push.mock.lastCall![0]).toContain("max_price=30000");
    expect(push.mock.lastCall![0]).toContain("supports_nfc=true");
    await userEvent.selectOptions(screen.getByLabelText("RAM"), "8");
    expect(push.mock.lastCall![0]).toContain("min_ram_gb=8");
  });

  it("clears a requirement instead of asking for its opposite", async () => {
    render(<FilterPanel state={withConstraint(EMPTY_STATE, "supports_nfc", true)} options={options} />);
    await userEvent.click(screen.getByLabelText("NFC"));
    expect(push.mock.lastCall![0]).not.toContain("supports_nfc");
  });
});
