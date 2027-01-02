import type { Cart, CompareResponse, ProductCard } from "@/types/api";

const spec = (key: string, label: string, value: string | null) => ({
  key, label, value: value ?? "Not listed", listed: value !== null,
});

/** Made up for tests. */
export const phone = (over: Partial<ProductCard> = {}): ProductCard => ({
  id: "FX001", title: "Alder Lite 4G", brand: "Alder", category: "phones", category_label: "Phones", price: 12999, currency: "INR",
  price_display: "₹12,999", availability: "in_stock", image_url: null, lead_feature: "Large text mode",
  highlights: [
    spec("ram_gb", "RAM", "8 GB"), spec("storage_gb", "Storage", "128 GB"),
    spec("battery_mah", "Battery capacity", "5000 mAh"), spec("supports_5g", "5G", "No"),
    spec("supports_nfc", "NFC", null),
  ],
  ...over,
}) as ProductCard;

const PICTURES = "https://amazon-berkeley-objects.s3.amazonaws.com/images/original";

/** Shaped like a record from the real catalogue: a picture, but no price and no stock. */
export const lamp = (over: Partial<ProductCard> = {}): ProductCard => phone({
  id: "B0TEST0001", title: "Testbrand Desk Lamp", brand: "Testbrand", category: "lighting", category_label: "Lighting", kind: "table-lamp",
  price: null, price_display: "Price not listed", availability: "unknown", image_url: `${PICTURES}/aa/one.jpg`,
  highlights: [spec("lumens", "Brightness", "450 lm"), spec("weight_kg", "Weight", "1.2 kg")], ...over,
});
export const lampPictures = ["one", "two"].map((name) => ({ url: `${PICTURES}/aa/${name}.jpg`, width: 900, height: 900 }));

export const cart = (quantity = 1): Cart => ({
  items: [{
    id: 7, product: phone(), quantity, line_total: 12999 * quantity,
    line_total_display: `₹${(12999 * quantity).toLocaleString("en-IN")}`, purchasable: true, problem: null,
  }],
  item_count: quantity, subtotal: 12999 * quantity,
  subtotal_display: `₹${(12999 * quantity).toLocaleString("en-IN")}`,
}) as unknown as Cart;

export const emptyCart = { items: [], item_count: 0, subtotal: 0, subtotal_display: "₹0" } as unknown as Cart;

export const comparison = {
  products: [phone(), phone({ id: "FX002", title: "Birch One 5G" })],
  rows: [
    { key: "ram_gb", label: "RAM", values: ["8 GB", "8 GB"], differs: false },
    { key: "supports_nfc", label: "NFC", values: ["Not listed", "Yes"], differs: true },
  ],
  summary: { text: "", claims: [], evidence: [] },
} as unknown as CompareResponse;

export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
