import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const results = (page: Page) => page.getByRole("region", { name: "Results" }).getByRole("article");

async function openFilters(page: Page) {
  const toggle = page.getByRole("button", { name: /^Filters/ });
  if (await toggle.isVisible()) await toggle.click();
}

test("a sentence becomes filters that can be changed by hand", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("searchbox").or(page.getByLabel("Describe the phone you need")).first().fill("5G phone under 30000 with 8GB RAM");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  const chips = page.getByRole("list", { name: "Active filters" });
  await expect(chips.getByRole("link", { name: "Remove Up to ₹30,000" })).toBeVisible();
  await expect(chips.getByRole("link", { name: /Remove .*RAM/ })).toBeVisible();
  const prices = await results(page).locator(".shelf-label").allTextContents();
  expect(prices.length).toBeGreaterThan(0);
  for (const price of prices) expect(Number(price.replace(/\D/g, ""))).toBeLessThanOrEqual(30000);

  await openFilters(page);
  // Two quick changes must both count.
  await page.getByRole("checkbox", { name: "NFC" }).check();
  await page.getByRole("checkbox", { name: "In stock" }).check();
  await expect(chips.getByRole("link", { name: /Remove .*stock/i })).toBeVisible();
  await expect(chips.getByRole("link", { name: /Remove .*NFC/ })).toBeVisible();
  await expect(chips.getByRole("link", { name: "Remove Up to ₹30,000" })).toBeVisible();
  await chips.getByRole("link", { name: "Remove Up to ₹30,000" }).click();
  await expect(chips.getByRole("link", { name: "Remove Up to ₹30,000" })).toHaveCount(0);
  await expect(chips.getByRole("link", { name: /Remove .*NFC/ })).toBeVisible();
});

test("sorting and pages", async ({ page }) => {
  await page.goto("/search");
  await page.getByRole("combobox", { name: "Sort by" }).selectOption("price_low");
  await expect(page).toHaveURL(/sort_by=price_low/);
  const prices = (await results(page).locator(".shelf-label").allTextContents())
    .map((text) => Number(text.replace(/\D/g, ""))).filter(Boolean);
  expect(prices).toEqual([...prices].sort((a, b) => a - b));
  await page.getByRole("link", { name: "Next" }).click();
  await expect(page.getByText(/Page 2 of/)).toBeVisible();
  await expect(page).toHaveURL(/sort_by=price_low/);
});

test("a search with no match says so", async ({ page }) => {
  await page.goto("/search?q=phone+under+2000");
  await expect(page.getByRole("heading", { name: "Nothing matches all of that" })).toBeVisible();
  await expect(results(page)).toHaveCount(0);
});

test("compare two phones", async ({ page }) => {
  await page.goto("/search");
  const cards = results(page);
  await cards.nth(0).getByRole("button", { name: /^Compare/ }).click();
  await cards.nth(1).getByRole("button", { name: /^Compare/ }).click();
  await page.getByRole("complementary", { name: "Phones to compare" }).getByRole("link", { name: "Compare" }).click();
  const table = page.getByRole("region", { name: "Comparison table" });
  for (const row of ["Price", "RAM", "Storage", "5G", "NFC", "Weight", "Water resistance"]) {
    await expect(table.getByRole("rowheader", { name: row, exact: true })).toBeVisible();
  }
  await expect(table.getByText("Not listed").first()).toBeVisible();
});

test("product page, cart and checkout preview", async ({ page }) => {
  await page.goto("/search?in_stock=true&interpret=false");
  await results(page).first().getByRole("heading").first().getByRole("link").click();
  await expect(page.getByRole("heading", { name: "Specifications" })).toBeVisible();
  await page.getByRole("button", { name: /^Add .* to cart$/ }).first().click();
  await expect(page.getByTestId("cart-count")).toHaveText("1");
  await page.getByRole("link", { name: /^Cart, 1/ }).click();
  const before = await page.getByTestId("subtotal").textContent();
  await page.getByRole("button", { name: "One more" }).click();
  await expect(page.getByTestId("cart-count")).toHaveText("2");
  expect(await page.getByTestId("subtotal").textContent()).not.toBe(before);
  await page.reload();
  await expect(page.getByTestId("cart-count")).toHaveText("2");
  await page.getByRole("link", { name: "Preview checkout" }).click();
  await expect(page.getByText(/no order|not.*order|preview/i).first()).toBeVisible();
  await expect(page.getByRole("button", { name: /pay|place order/i })).toHaveCount(0);
  await page.getByRole("link", { name: "Back to cart" }).click();
  await page.getByRole("button", { name: /^Remove/ }).click();
  await expect(page.getByText("Your cart is empty")).toBeVisible();
});

test("Shoppie keeps earlier requirements and cites the catalogue", async ({ page }) => {
  await page.goto("/search");
  await page.getByRole("button", { name: "Ask Shoppie" }).last().click();
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  const ask = async (text: string) => {
    await shoppie.getByRole("textbox").fill(text);
    await shoppie.getByRole("button", { name: "Send" }).click();
    await expect(shoppie.getByRole("textbox")).toHaveValue("");
    await expect(shoppie.getByText(/match your search/).last()).toBeVisible();
  };
  await ask("Find me a phone under 40000");
  await expect(page).toHaveURL(/max_price=40000/);
  await ask("Only Cedar");
  await expect(page).toHaveURL(/brands_include=Cedar/);
  await ask("Now prioritise battery");
  await expect(page).toHaveURL(/max_price=40000.*brands_include=Cedar.*preferences=battery/);
  await shoppie.getByText("Where this comes from").last().click();
  await expect(shoppie.getByText(/Catalogue record/).last()).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(shoppie).toBeHidden();
});

test("bad links and API failures get a plain message", async ({ page }) => {
  await page.goto("/search?min_ram_gb=lots&interpret=false");
  await expect(page.getByText("That search link isn't valid")).toBeVisible();
  expect((await page.goto("/products/nothing-here"))?.status()).toBe(404);
  await page.route("**/api/cart", (route) => route.fulfill({ status: 503, body: "down" }));
  await page.goto("/cart");
  await expect(page.getByText("We couldn't load your cart")).toBeVisible();
});

for (const path of ["/", "/search?q=5G+phone+under+35000", "/products/FX005", "/compare?ids=FX005,FX006", "/cart"]) {
  test(`accessible and no sideways scroll: ${path}`, async ({ page }) => {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
    expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(" ")}`)).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  });
}

test("every page says nothing can be bought", async ({ page }) => {
  for (const path of ["/", "/search", "/products/FX005", "/compare", "/cart", "/checkout"]) {
    await page.goto(path);
    await expect(page.getByText("These are sample phones, not real products. Nothing can be bought.")).toBeVisible();
  }
});

test("browse by brand and category, then return to a viewed phone", async ({ page }) => {
  await page.goto("/");
  const shop = page.getByRole("navigation", { name: "Shop by" });
  await shop.getByRole("button", { name: "Brands" }).click();
  await page.keyboard.press("Escape");
  await expect(shop.getByRole("list", { name: "Brands" })).toHaveCount(0);
  await shop.getByRole("button", { name: "Brands" }).click();
  await shop.getByRole("link", { name: /^Maple/ }).click();
  await expect(page).toHaveURL(/brands_include=Maple/);
  await expect(results(page)).toHaveCount(12);
  for (const card of await results(page).all()) await expect(card).toContainText("Maple");

  await shop.getByRole("link", { name: "5G phones" }).click();
  await expect(page.getByRole("link", { name: "Remove 5G" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Remove Brand: Maple" })).toHaveCount(0);
  const name = await results(page).first().getByRole("heading").first().getByRole("link").getAttribute("aria-label");
  await results(page).first().getByRole("heading").first().getByRole("link").click();
  await expect(page.getByRole("heading", { level: 1, name: name! })).toBeVisible();
  await expect(page.getByRole("region", { name: "How it compares here" })).toBeVisible();
  await page.getByRole("link", { name: "Specora" }).first().click();
  await expect(page.getByRole("heading", { name: "Recently viewed" })).toBeVisible();
});
