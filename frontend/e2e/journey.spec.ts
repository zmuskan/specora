/** One shopper from the home page to the checkout preview, checking the page against the API at each turn. */
import { expect, test } from "@playwright/test";

test("a whole visit", async ({ page, isMobile }) => {
  test.setTimeout(90_000);
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("response", (response) => response.status() >= 400 && problems.push(`${response.status()} ${response.url()}`));

  const cards = page.getByRole("region", { name: "Results" }).getByRole("article");
  const titles = () => cards.getByRole("heading", { level: 3 }).getByRole("link").evaluateAll((links) => links.map((link) => link.getAttribute("aria-label")!));
  /** The page shows exactly what the API returns for the address in the address bar. */
  const matchesApi = async () => {
    const address = new URL(page.url());
    address.searchParams.delete("asked");
    const answer = await (await page.request.get(`/api/search${address.search}`)).json();
    await expect(page.getByText(new RegExp(`^${answer.total} products? match`)).first()).toBeVisible();
    await expect.poll(titles).toEqual(answer.items.map((item: { product: { title: string } }) => item.product.title));
    const chips = page.getByRole("list", { name: "Active filters" });
    for (const filter of answer.filters) await expect(chips.getByRole("link", { name: `Remove ${filter.label}` })).toBeVisible();
  };
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  const ask = async (text: string) => {
    const answers = await shoppie.getByText("Where this comes from").count();
    await shoppie.getByRole("textbox").fill(text);
    await shoppie.getByRole("button", { name: "Send" }).click();
    await expect(shoppie.getByText("Where this comes from")).toHaveCount(answers + 1);
  };
  const query = "5G phone under ₹35,000 with good battery";
  let first = "";

  await test.step("discover, then search", async () => {
    await page.goto("/");
    await page.getByRole("button", { name: isMobile ? "Menu" : "Discover" }).click();
    await expect(isMobile ? page.getByRole("dialog", { name: "Menu" }) : page.getByRole("navigation", { name: "Discover" })).toBeVisible();
    await (isMobile ? page.getByRole("dialog", { name: "Menu" }) : page.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Everything" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Everything in the catalogue" })).toBeVisible();
    await page.locator("#results-search").fill(query);
    await page.locator("#results-search").press("Enter");
    await expect(page.getByRole("heading", { level: 1 })).toContainText(query);
    await matchesApi();
  });

  await test.step("filter and sort", async () => {
    if (isMobile) await page.getByRole("button", { name: /^Filters/ }).click();
    await page.getByRole("combobox", { name: "RAM" }).selectOption("8");
    if (isMobile) await page.getByRole("button", { name: /^Show \d+ product/ }).click();
    await expect(page).toHaveURL(/min_ram_gb=8/);
    await matchesApi();
    await page.getByRole("combobox", { name: "Sort by" }).selectOption("price_low");
    await expect(page).toHaveURL(/sort_by=price_low/);
    await matchesApi();
  });

  const results = page.url();
  await test.step("read a phone's specifications and choose it", async () => {
    first = (await titles())[0]!;
    await cards.first().getByRole("heading").first().getByRole("link").click();
    await expect(page.getByRole("heading", { level: 1, name: first })).toBeVisible();
    const phone = await (await page.request.get(`/api/products/${page.url().split("/").pop()}`)).json();
    const table = page.getByRole("region", { name: "Specifications" });
    for (const spec of phone.specifications.filter((item: { key: string }) => item.key !== "availability"))
      await expect(table.locator("dl > div").filter({ has: page.getByText(spec.label, { exact: true }) }).first()).toContainText(spec.value);
    await page.getByRole("button", { name: `Compare ${first}`, exact: true }).first().click();
    await page.getByRole("link", { name: "Back to your results" }).click();
    await expect(page).toHaveURL(results);
    await matchesApi();
  });

  await test.step("compare two", async () => {
    const second = (await titles())[1]!;
    await page.getByRole("button", { name: `Compare ${second}`, exact: true }).click();
    await page.getByRole("complementary", { name: "Products to compare" }).getByRole("link", { name: "Compare" }).click();
    const table = page.getByRole("region", { name: "Comparison table" });
    for (const title of [first, second]) await expect(table.getByRole("link", { name: title, exact: true })).toBeVisible();
    const all = await table.getByRole("rowheader").count();
    await page.getByLabel("Show only differences").check();
    expect(await table.getByRole("rowheader").count()).toBeLessThan(all);
    await page.goBack();
    await matchesApi();
  });

  await test.step("fill the cart and keep it", async () => {
    await page.getByRole("button", { name: /^Add .* to cart$/ }).first().click();
    await page.getByRole("link", { name: "Cart, 1 item" }).click();
    await page.getByRole("button", { name: "One more" }).click();
    await expect(page.getByTestId("cart-count")).toHaveText("2");
    await page.getByRole("link", { name: "Continue shopping" }).click();
    await expect(page).toHaveURL(results);
    await page.reload();
    await expect(page.getByTestId("cart-count")).toHaveText("2");
    await expect(page.getByRole("complementary", { name: "Products to compare" })).toBeVisible();
  });

  await test.step("narrow it down with Shoppie", async () => {
    await page.getByRole("link", { name: "Clear all" }).click();
    await expect(page).toHaveURL(/\/search$/);
    await page.getByRole("button", { name: "Ask Shoppie" }).first().click();
    await ask("I need a phone under ₹30,000 with 8GB RAM.");
    await expect(page).toHaveURL(/max_price=30000.*min_ram_gb=8/);
    await matchesApi();
    await ask("only Cedar");
    await expect(page).toHaveURL(/max_price=30000.*min_ram_gb=8.*brands_include=Cedar/);
    await matchesApi();
    const pick = shoppie.getByRole("link", { name: /^Cedar/ }).last();
    const href = await pick.getAttribute("href");
    await pick.click();
    await expect(page).toHaveURL(new RegExp(`${href}$`));
    if (await shoppie.isVisible()) await shoppie.getByRole("button", { name: "Close Shoppie" }).click();
    await expect(shoppie).toBeHidden();
  });

  await test.step("preview the checkout, where nothing can be bought", async () => {
    await page.getByRole("link", { name: "Cart, 2 items" }).click();
    await page.getByRole("link", { name: "Preview checkout" }).click();
    await expect(page.getByText(/No order is placed and no payment is taken/)).toBeVisible();
    await expect(page.getByRole("button", { name: /pay|order|buy|confirm/i })).toHaveCount(0);
    await expect(page.getByRole("main").locator("input, form")).toHaveCount(0);
  });
  expect(problems).toEqual([]);
});
