import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CompareTable } from "@/components/comparison/compare-table";
import { FilterPanel } from "@/components/filters/filter-panel";
import { Gallery } from "@/components/products/gallery";
import { ProductCard } from "@/components/products/product-card";
import { Specifications } from "@/components/products/specifications";
import { ShopProvider } from "@/hooks/use-shop";
import { EMPTY_STATE, withConstraint } from "@/lib/search-state";
import type { FilterOptions, ProductDetail } from "@/types/api";

import { comparison, emptyCart, json, phone } from "./data";
import { push } from "./setup";

beforeEach(() => vi.stubGlobal("fetch", vi.fn(async () => json(emptyCart))));
const show = (ui: React.ReactNode) => render(<ShopProvider>{ui}</ShopProvider>);

describe("product card", () => {
  it("names a missing value instead of leaving it out", () => {
    const highlights = phone().highlights.map((spec) => (spec.key === "battery_mah" ? { ...spec, value: "Not listed", listed: false } : spec));
    show(<ProductCard product={phone({ highlights })} />);
    expect(screen.getByText("Battery").nextSibling).toHaveTextContent("Not listed");
    expect(screen.getByText("RAM").nextSibling).toHaveTextContent("8 GB");
  });

  it("shows stock only when it is a problem", () => {
    const { rerender } = show(<ProductCard product={phone()} />);
    expect(screen.queryByText(/stock/i)).not.toBeInTheDocument();
    rerender(<ShopProvider><ProductCard product={phone({ availability: "unknown" })} /></ShopProvider>);
    expect(screen.getByText("Stock not listed")).toBeInTheDocument();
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

describe("pictures", () => {
  it("never pass an illustration off as the phone", async () => {
    show(<Gallery product={phone()} />);
    expect(screen.getByRole("img")).toHaveAccessibleName("Illustration of a phone, not a photograph of Alder Lite 4G");
    expect(screen.getByText(/no photograph of this phone/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Front" }));
    expect(screen.getByRole("button", { name: "Front" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Back" })).toHaveAttribute("aria-pressed", "false");
  });

  it("show the catalogue's own picture alone, and a named illustration if it fails to load", () => {
    show(<Gallery product={phone({ image_url: "https://example.com/a.jpg" })} />);
    expect(screen.queryByRole("group", { name: "Views" })).not.toBeInTheDocument();
    fireEvent.error(screen.getByRole("img", { name: "Alder Lite 4G" }));
    expect(screen.getByRole("img")).toHaveAccessibleName(/^Illustration of a phone/);
  });
});

describe("specifications", () => {
  it("separate a missing value from a negative one", () => {
    const product = { ...phone(), specifications: phone().highlights, other_attributes: {}, source: "test", source_record: "FX001" };
    render(<Specifications product={product as unknown as ProductDetail} />);
    expect(screen.getByText("5G").nextSibling).toHaveTextContent(/^No$/);
    expect(screen.getByText("NFC").nextSibling).toHaveTextContent("Not listed");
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

  it("marks plain measures and stays silent on ones that prove nothing", () => {
    const row = (key: string, label: string, values: string[]) => ({ key, label, values, differs: true });
    show(<CompareTable data={{ ...comparison, rows: [
      row("weight_g", "Weight", ["189 g", "172 g"]),
      row("main_camera_mp", "Main camera resolution", ["108 MP", "50 MP"]),
      row("storage_gb", "Storage", ["256 GB", "Not listed"]),
    ] }} />);
    expect(screen.getByRole("cell", { name: "172 g Lightest" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "108 MP" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "256 GB" })).toBeInTheDocument();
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
