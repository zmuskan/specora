import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CompareTable } from "@/components/comparison/compare-table";
import { FilterPanel } from "@/components/filters/filter-panel";
import { Gallery } from "@/components/products/gallery";
import { ProductCard } from "@/components/products/product-card";
import { Specifications } from "@/components/products/specifications";
import { ShopProvider } from "@/hooks/use-shop";
import { EMPTY_STATE, withAttribute, withConstraint } from "@/lib/search-state";
import type { FilterOptions, ProductDetail } from "@/types/api";

import { comparison, emptyCart, json, lamp, lampPictures, phone } from "./data";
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

  it("keeps a product with no listed price or stock as a choice, without naming a price", () => {
    show(<ProductCard product={lamp()} />);
    expect(screen.getByRole("button", { name: "Add Testbrand Desk Lamp to cart" })).toBeEnabled();
    expect(screen.queryByText(/₹|price|stock/i)).not.toBeInTheDocument();
    expect(screen.getByText("Brightness").nextSibling).toHaveTextContent("450 lm");
  });

  it("limits comparison to three products", async () => {
    show(<>{["A", "B", "C", "D"].map((id) => <ProductCard key={id} product={phone({ id, title: id })} />)}</>);
    for (const id of ["A", "B", "C", "D"]) await userEvent.click(screen.getByRole("button", { name: `Compare ${id}` }));
    expect(screen.getByRole("button", { name: "Compare C" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Compare D" })).toHaveAttribute("aria-pressed", "false");
  });
});

describe("pictures", () => {
  it("never pass an illustration off as the phone", async () => {
    show(<Gallery product={{ ...phone(), images: [] }} />);
    expect(screen.getByRole("img")).toHaveAccessibleName("Illustration of a phone, not a photograph of Alder Lite 4G");
    expect(screen.getByText(/no photograph of this phone/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Front" }));
    expect(screen.getByRole("button", { name: "Front" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Back" })).toHaveAttribute("aria-pressed", "false");
  });

  it("show every picture the listing has, and never a drawing in place of one that fails", async () => {
    show(<Gallery product={{ ...lamp(), images: lampPictures }} />);
    await userEvent.click(screen.getByRole("button", { name: "Picture 2" }));
    const picture = screen.getByRole("img", { name: "Testbrand Desk Lamp" });
    expect(decodeURIComponent(picture.getAttribute("src")!)).toContain("two.jpg");
    fireEvent.error(picture);
    expect(screen.getByText("No picture of Testbrand Desk Lamp")).toBeInTheDocument();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });

  it("says so when a product has none", () => {
    show(<Gallery product={{ ...lamp({ image_url: null }), images: [] }} />);
    expect(screen.getByText("No picture of Testbrand Desk Lamp")).toBeInTheDocument();
  });
});

describe("specifications", () => {
  it("separate a missing value from a negative one", () => {
    const product = { ...phone(), specifications: phone().highlights, other_attributes: {}, attribute_sources: {}, source_info: { name: "test" }, source_record: "FX001" };
    render(<Specifications product={product as unknown as ProductDetail} />);
    expect(screen.getByText("5G").nextSibling).toHaveTextContent(/^No$/);
    expect(screen.getByText("NFC").nextSibling).toHaveTextContent("Not listed");
  });

  it("quote where a value was read and name what is missing", () => {
    const specifications = [...lamp().highlights, { key: "dimmable", label: "Dimmable", value: "Not listed", listed: false }];
    const product = { ...lamp(), specifications, other_attributes: {}, attribute_sources: { lumens: "a bright 450-lumen bulb" }, source_info: { name: "test" }, source_record: "B0TEST0001" };
    render(<Specifications product={product as unknown as ProductDetail} />);
    expect(screen.getByText("“a bright 450-lumen bulb”")).toBeInTheDocument();
    expect(screen.getByText(/Not listed here: dimmable/)).toBeInTheDocument();
  });
});

describe("comparison table", () => {
  it("shows missing values as not listed and can hide equal rows", async () => {
    show(<CompareTable data={comparison} />);
    expect(screen.getByRole("cell", { name: "Not listed" })).toBeInTheDocument();
    expect(screen.getByRole("rowheader", { name: "RAM" })).toBeInTheDocument();
    await userEvent.click(screen.getByLabelText("Show only differences"));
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
    facets: [], brands: [{ name: "Alder", count: 12 }], ram_gb: [4, 8], storage_gb: [128], water_ratings: ["IP67"],
    price_min: 8999, price_max: 50000,
  } as unknown as FilterOptions;
  const shelf = (key: string, label: string, kinds: [string, string][]) =>
    ({ key, label, group: "Home", count: 9, image_url: null, kinds: kinds.map(([kind, name]) => ({ key: kind, label: name, count: 3 })) });
  const shelves = [shelf("phones", "Phones", [["phone", "Phones"]])];
  const many = [...shelves, shelf("lighting", "Lighting", [["light-bulb", "Light bulbs"], ["table-lamp", "Table lamps"]])];
  const facts = {
    ...options, ram_gb: [], price_min: null, price_max: null,
    facets: [
      { key: "dimmable", label: "Dimmable", type: "flag", unit: "", listed: 4, total: 9, options: [{ value: "Yes", count: 3 }], low: null, high: null },
      { key: "lumens", label: "Brightness", type: "min", unit: "lm", listed: 4, total: 9, options: [], low: 200, high: 1600 },
      { key: "colour", label: "Colour", type: "options", unit: "", listed: 6, total: 9, options: [{ value: "Black", count: 3 }, { value: "White", count: 3 }], low: null, high: null },
    ],
  } as unknown as FilterOptions;
  const latest = () => new URLSearchParams(String(push.mock.lastCall![0]).split("?")[1]);

  it("offers a category's own facts and no phone filters beside them", async () => {
    render(<FilterPanel state={withConstraint(EMPTY_STATE, "categories", ["lighting"])} options={facts} categories={many} />);
    expect(screen.queryByLabelText("NFC")).not.toBeInTheDocument();
    expect(screen.queryByText("Price")).not.toBeInTheDocument();
    await userEvent.click(screen.getByLabelText(/Dimmable/));
    expect(latest().getAll("attributes")).toEqual(["dimmable:yes"]);
    await userEvent.type(screen.getByLabelText(/Brightness/), "800{Enter}");
    expect(latest().getAll("attributes")).toEqual(["lumens:>=800"]);
    await userEvent.click(screen.getByLabelText(/Table lamps/));
    expect(latest().get("kinds")).toBe("table-lamp");
  });

  it("joins choices of one fact and leaves them behind with the category", async () => {
    const state = withAttribute(withConstraint(EMPTY_STATE, "categories", ["lighting"]), "colour", "Black");
    render(<FilterPanel state={state} options={facts} categories={many} />);
    await userEvent.click(screen.getByLabelText(/White/));
    expect(latest().getAll("attributes")).toEqual(["colour:Black|White"]);
    await userEvent.click(screen.getByRole("button", { name: "All categories" }));
    expect(latest().has("attributes") || latest().has("categories")).toBe(false);
  });

  it("adds to the filters already there", async () => {
    render(<FilterPanel state={withConstraint(EMPTY_STATE, "max_price", 30000)} options={options} categories={shelves} />);
    await userEvent.click(screen.getByLabelText("NFC"));
    expect(push.mock.lastCall![0]).toContain("max_price=30000");
    expect(push.mock.lastCall![0]).toContain("supports_nfc=true");
    await userEvent.selectOptions(screen.getByLabelText("RAM"), "8");
    expect(push.mock.lastCall![0]).toContain("min_ram_gb=8");
  });

  it("clears a requirement instead of asking for its opposite", async () => {
    render(<FilterPanel state={withConstraint(EMPTY_STATE, "supports_nfc", true)} options={options} categories={shelves} />);
    await userEvent.click(screen.getByLabelText("NFC"));
    expect(push.mock.lastCall![0]).not.toContain("supports_nfc");
  });
});
