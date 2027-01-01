import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const results = (page: Page) => page.getByRole("region", { name: "Results" }).getByRole("article");

/** Small screens keep the filters in a drawer. Says whether it was opened. */
async function openFilters(page: Page): Promise<boolean> {
  const toggle = page.getByRole("button", { name: /^Filters/ });
  if (!(await toggle.isVisible())) return false;
  await toggle.click();
  await expect(page.getByRole("dialog", { name: "Filters" })).toBeVisible();
  return true;
}

test("a sentence becomes filters that can be changed by hand", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Describe the phone you need").fill("5G phone under 30000 with 8GB RAM");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  const chips = page.getByRole("list", { name: "Active filters" });
  await expect(chips.getByRole("link", { name: "Remove Up to ₹30,000" })).toBeVisible();
  await expect(chips.getByRole("link", { name: /Remove .*RAM/ })).toBeVisible();
  const prices = await results(page).locator("[data-price]").allTextContents();
  expect(prices.length).toBeGreaterThan(0);
  for (const price of prices) expect(Number(price.replace(/\D/g, ""))).toBeLessThanOrEqual(30000);

  const inDrawer = await openFilters(page);
  // Two quick changes must both count.
  await page.getByRole("checkbox", { name: "NFC" }).check();
  await page.getByRole("checkbox", { name: "In stock" }).check();
  if (inDrawer) await page.getByRole("button", { name: /^Show \d+ phones?$/ }).click();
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
  const prices = (await results(page).locator("[data-price]").allTextContents())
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
    await expect(page.getByText("Demonstration catalogue · No purchases available")).toBeVisible();
    await expect(page.getByRole("contentinfo")).toContainText("These are sample phones, not real products.");
  }
});

/** The desktop panel or the phone menu. Both hold the same links. */
async function openShopLinks(page: Page) {
  const menu = page.getByRole("button", { name: "Menu" });
  if (await menu.isVisible()) {
    await menu.click();
    return page.getByRole("dialog", { name: "Menu" });
  }
  await page.getByRole("button", { name: "Discover" }).click();
  return page.getByRole("navigation", { name: "Discover" });
}

test("browse by brand and category, then return to a viewed phone", async ({ page }) => {
  await page.goto("/");
  let links = await openShopLinks(page);
  await expect(links).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(links).toBeHidden();
  links = await openShopLinks(page);
  await links.getByRole("list", { name: "Brands" }).getByRole("link", { name: /^Maple/ }).click();
  await expect(page).toHaveURL(/brands_include=Maple/);
  await expect(results(page)).toHaveCount(12);
  for (const card of await results(page).all()) await expect(card).toContainText("Maple");

  links = await openShopLinks(page);
  await links.getByRole("link", { name: /^5G phones/ }).click();
  await expect(page.getByRole("link", { name: "Remove 5G" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Remove Brand: Maple" })).toHaveCount(0);
  const name = await results(page).first().getByRole("heading").first().getByRole("link").getAttribute("aria-label");
  await results(page).first().getByRole("heading").first().getByRole("link").click();
  await expect(page.getByRole("heading", { level: 1, name: name! })).toBeVisible();
  await expect(page.getByRole("region", { name: "Why this phone?" })).toBeVisible();
  await page.getByRole("link", { name: "Specora" }).first().click();
  await expect(page.getByRole("heading", { name: "Recently viewed" })).toBeVisible();
});

test("a home page question opens Shoppie and its next step works", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Find a 5G phone under ₹25,000" }).click();
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  await expect(shoppie.getByText(/match your search/)).toBeVisible();
  await expect(page).toHaveURL(/max_price=25000/);
  await shoppie.getByRole("button", { name: "Compare the first two" }).click();
  await shoppie.getByRole("link", { name: "See the full comparison" }).click();
  await expect(page.getByRole("region", { name: "Comparison table" })).toBeVisible();
  await page.getByRole("link", { name: /^Remove .* from the comparison$/ }).first().click();
  await expect(page.getByRole("heading", { name: "Choose two or three phones" })).toBeVisible();
});

for (const width of [360, 768, 1024, 1280, 1440]) {
  test(`no sideways scroll at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    for (const path of ["/", "/search?q=5G+phone", "/products/FX005", "/compare?ids=FX005,FX006,FX021", "/cart"]) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), path).toBeLessThanOrEqual(0);
    }
  });
}

test("everything opens and closes from the keyboard", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "needs a keyboard");
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  const search = page.getByRole("button", { name: "Search phones" });
  await search.press("Enter");
  await expect(page.locator("#site-search")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(search).toBeFocused();
  const ask = page.getByRole("button", { name: "Ask Shoppie" }).first();
  await ask.press("Enter");
  await expect(page.getByRole("dialog", { name: "Shoppie" }).getByRole("textbox")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(ask).toBeFocused();
});
