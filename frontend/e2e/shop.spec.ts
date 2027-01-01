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
  await page.getByLabel("Describe what you need").first().fill("5G phone under 30000 with 8GB RAM");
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
  if (inDrawer) await page.getByRole("button", { name: /^Show \d+ products?$/ }).click();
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
  await page.getByRole("complementary", { name: "Products to compare" }).getByRole("link", { name: "Compare" }).click();
  const table = page.getByRole("region", { name: "Comparison table" });
  for (const row of ["Price", "RAM", "Storage", "5G", "NFC", "Weight", "Water resistance"]) {
    await expect(table.getByRole("rowheader", { name: row, exact: true })).toBeVisible();
  }
  // Missing for all: named once below. Missing for one: shown in its own cell.
  await expect(page.getByText(/Not listed for any of these: .*operating system/)).toBeVisible();
  await page.goto("/compare?ids=FX005,FX009");
  await expect(table.getByRole("row", { name: /^Water resistance/ }).getByRole("cell", { name: "Not listed" })).toBeVisible();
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
    await expect(page.getByText(/^Demonstration shop.*No purchases available$/)).toBeVisible();
    await expect(page.getByRole("contentinfo")).toContainText("Nothing can be bought here and no payment is taken.");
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

test("browse by brand and category, then return to a viewed product", async ({ page }) => {
  await page.goto("/");
  let links = await openShopLinks(page);
  await expect(links).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(links).toBeHidden();
  links = await openShopLinks(page);
  await links.getByRole("list", { name: "Brands" }).getByRole("link", { name: /^Solimo/ }).click();
  await expect(page).toHaveURL(/brands_include=Solimo/);
  await expect(results(page)).toHaveCount(12);
  for (const card of await results(page).all()) await expect(card).toContainText("Solimo");

  links = await openShopLinks(page);
  await links.getByRole("link", { name: /^Headphones/ }).click();
  await expect(page.getByRole("link", { name: "Remove Headphones" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Remove Brand: Solimo" })).toHaveCount(0);
  const name = await results(page).first().getByRole("heading").first().getByRole("link").getAttribute("aria-label");
  await results(page).first().getByRole("heading").first().getByRole("link").click();
  await expect(page.getByRole("heading", { level: 1, name: name! })).toBeVisible();
  await expect(page.getByRole("region", { name: "Why this one?" })).toBeVisible();
  await page.getByRole("link", { name: "Specora" }).first().click();
  await expect(page.getByRole("heading", { name: "Recently viewed" })).toBeVisible();
});

test("a home page question opens Shoppie and its next step works", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Show me Bluetooth speakers" }).click();
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  await expect(shoppie.getByText(/match your search/)).toBeVisible();
  await expect(page).toHaveURL(/kinds=speaker.*bluetooth/);
  await shoppie.getByRole("button", { name: "Compare the first two" }).click();
  await shoppie.getByRole("link", { name: "See the full comparison" }).click();
  await expect(page.getByRole("region", { name: "Comparison table" })).toBeVisible();
  await page.getByRole("link", { name: /^Remove .* from the comparison$/ }).first().click();
  await expect(page.getByRole("heading", { name: "Choose two or three products" })).toBeVisible();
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
  const search = page.getByRole("button", { name: "Search products" });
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

const search = async (page: Page, query: string) => {
  await page.getByRole("search").first().getByRole("textbox").fill(query);
  await page.getByRole("search").first().getByRole("textbox").press("Enter");
};

test("results, count and chips are the ones the API returns, and the sentence survives changes", async ({ page, request }) => {
  const query = "5G phone under ₹35,000 with good battery";
  await page.goto("/search");
  await search(page, query);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(query);
  const api = await (await request.get(`/api/search?q=${encodeURIComponent(query)}`)).json();
  await expect(page.getByText(`${api.total} products match your search.`)).toBeVisible();
  const shown = await results(page).getByRole("heading", { level: 3 }).getByRole("link").evaluateAll((links) => links.map((link) => link.getAttribute("aria-label")));
  expect(shown).toEqual(api.items.map((item: { product: { title: string } }) => item.product.title));
  const chips = page.getByRole("list", { name: "Active filters" });
  for (const filter of api.filters) await expect(chips.getByRole("link", { name: `Remove ${filter.label}` })).toBeVisible();

  const inDrawer = await openFilters(page);
  await page.getByRole("combobox", { name: "RAM" }).selectOption("8");
  if (inDrawer) await page.getByRole("button", { name: /^Show \d+ products?$/ }).click();
  await expect(page).toHaveURL(/min_ram_gb=8/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(query);
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(query);
  await expect(chips.getByRole("link", { name: /RAM/ })).toBeVisible();
  await expect(chips.getByRole("link", { name: "Remove Up to ₹35,000" })).toBeVisible();
  await chips.getByRole("link", { name: "Clear all" }).click();
  await expect(chips).toHaveCount(0);
});

test("an empty search shows everything and nonsense is not passed off as a match", async ({ page }) => {
  await page.goto("/");
  await search(page, "   ");
  await expect(page).toHaveURL(/\/search$/);
  await expect(page.getByRole("heading", { level: 1, name: "Everything in the catalogue" })).toBeVisible();
  await search(page, "qwzx vbnk");
  await expect(page.getByText(/Nothing matches all of that|closest matches by meaning/).first()).toBeVisible();
});

test("the comparison list lasts, grows and shrinks", async ({ page }) => {
  await page.goto("/search?sort_by=price_low&interpret=false");
  const choose = (index: number) => results(page).nth(index).getByRole("button", { name: /^Compare/ }).click();
  await choose(0);
  await choose(1);
  await page.goto("/products/FX005");
  await expect(page.getByRole("button", { name: "Compare Alder Pro 4G" }).first()).toHaveAttribute("aria-pressed", "false");
  await page.getByRole("button", { name: "Compare Alder Pro 4G" }).first().click();
  await page.goto("/search");
  await page.reload();
  await page.getByRole("complementary", { name: "Products to compare" }).getByRole("link", { name: "Compare" }).click();
  const table = page.getByRole("region", { name: "Comparison table" });
  await expect(table.getByRole("columnheader")).toHaveCount(3);
  const rows = await table.getByRole("rowheader").count();
  await page.getByLabel("Show only differences").check();
  expect(await table.getByRole("rowheader").count()).toBeLessThan(rows);
  await page.getByRole("link", { name: "Remove Alder Pro 4G from the comparison" }).click();
  await expect(table.getByRole("columnheader")).toHaveCount(2);
  await page.getByRole("link", { name: "Add another" }).click();
  await choose(5);
  await page.getByRole("complementary", { name: "Products to compare" }).getByRole("link", { name: "Compare" }).click();
  await expect(table.getByRole("columnheader")).toHaveCount(3);
});

test("a fourth phone is refused with a reason", async ({ page }) => {
  await page.goto("/search");
  for (const index of [0, 1, 2, 3]) await results(page).nth(index).getByRole("button", { name: /^Compare/ }).click();
  await expect(page.getByText("You can compare 3 products at a time. Remove one first.")).toBeVisible();
});

test("the cart is the same everywhere, in order, and refuses what it must", async ({ page }) => {
  await page.goto("/products/FX005");
  const add = page.getByRole("button", { name: "Add Alder Pro 4G to cart" }).first();
  await add.click();
  await expect(page.getByText("1 in your cart.")).toBeVisible();
  await page.goto("/products/FX018"); // listed as out of stock
  await expect(page.getByRole("button", { name: "Not available" }).first()).toBeDisabled();
  for (const [body, status] of [[{ product_id: "FX018", quantity: 1 }, 409], [{ product_id: "NOPE", quantity: 1 }, 404], [{ product_id: "FX005", quantity: 0 }, 422]] as const) {
    expect((await page.request.post("/api/cart/items", { data: body })).status()).toBe(status);
  }
  await page.goto("/cart");
  const fewer = page.getByRole("button", { name: "One fewer" });
  await expect(fewer).toBeDisabled();
  await page.getByRole("button", { name: "One more" }).click();
  await expect(page.getByTestId("subtotal")).toHaveText("₹69,998");
  await fewer.click();
  await expect(page.getByTestId("subtotal")).toHaveText("₹34,999");
  await expect(page.getByTestId("cart-count")).toHaveText("1");
  await page.getByRole("link", { name: "Continue shopping" }).click();
  await expect(page).toHaveURL(/\/search/);
  await expect(page.getByTestId("cart-count")).toHaveText("1");
});

test("Shoppie and the filters share one set of requirements", async ({ page }) => {
  await page.goto("/search");
  const open = () => page.getByRole("button", { name: "Ask Shoppie" }).last().click();
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  const answers = shoppie.getByText("Where this comes from");
  let count = 0;
  const ask = async (text: string) => {
    await shoppie.getByRole("textbox").fill(text);
    await shoppie.getByRole("button", { name: "Send" }).click();
    await expect(answers).toHaveCount(++count);
  };
  await open();
  await ask("I need a phone under ₹30,000 with 8GB RAM.");
  await ask("Only Cedar.");
  await expect(page).toHaveURL(/max_price=30000.*min_ram_gb=8.*brands_include=Cedar/);
  await ask("Which one has the better battery?");
  await expect(shoppie.getByText(/has the largest listed battery/)).toBeVisible();
  await ask("Show me cheaper alternatives.");
  await expect(page).toHaveURL(/max_price=30000.*min_ram_gb=8.*brands_include=Cedar.*sort_by=price_low/);

  await shoppie.getByRole("button", { name: "Close Shoppie" }).click();
  await page.getByRole("link", { name: "Remove Brand: Cedar" }).click();
  await expect(page).not.toHaveURL(/Cedar/);
  await open();
  await expect(shoppie.getByText(/Your requirements changed after that answer/)).toBeVisible();
  await ask("Only in stock");
  await expect(page).toHaveURL(/max_price=30000.*min_ram_gb=8.*in_stock=true/);
  await expect(page).not.toHaveURL(/Cedar/);

  await page.reload();
  await open();
  await expect(shoppie.getByText("Only Cedar.")).toBeVisible();
  await shoppie.getByRole("button", { name: "Start over" }).click();
  await expect(shoppie.getByText("Only Cedar.")).toHaveCount(0);
  await expect(page).toHaveURL(/\/search$/);
});

test("on a product page Shoppie knows which phone is meant", async ({ page }) => {
  await page.goto("/products/FX005");
  await page.getByRole("button", { name: "Ask Shoppie", exact: true }).last().click();
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  await shoppie.getByRole("textbox").fill("Does it have NFC?");
  await shoppie.getByRole("textbox").press("Enter");
  await expect(shoppie.getByText(/Alder Pro 4G .*NFC/).first()).toBeVisible();
  await shoppie.getByRole("button", { name: "Show me something similar" }).click();
  await expect(shoppie.getByText(/In place of Alder Pro 4G/)).toBeVisible();
});

test("Shoppie reports a failure and can try again", async ({ page }) => {
  let down = true;
  await page.route("**/api/chat", (route) => (down ? route.fulfill({ status: 200, body: '{"odd":1}' }) : route.continue()));
  await page.goto("/search");
  await page.getByRole("button", { name: "Ask Shoppie" }).last().click();
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  await shoppie.getByRole("textbox").fill("phone under 20000");
  await shoppie.getByRole("textbox").press("Enter");
  await expect(shoppie.getByText(/couldn't read/)).toBeVisible();
  await expect(page).toHaveURL(/\/search$/);
  down = false;
  await shoppie.getByRole("button", { name: "Try again" }).click();
  await expect(shoppie.getByText(/match your search/)).toBeVisible();
  await expect(shoppie.getByText("phone under 20000", { exact: true })).toHaveCount(1);
});
