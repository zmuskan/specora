/** Real catalogue records, in several departments: what the shelves, filters and Shoppie do with them. */
import { expect, test, type Page } from "@playwright/test";

const results = (page: Page) => page.getByRole("region", { name: "Results" }).getByRole("article");
const total = async (page: Page, search: string) => (await (await page.request.get(`/api/search?${search}`)).json()).total as number;

test("each department offers its own filters", async ({ page, isMobile }) => {
  const filters = async (path: string) => {
    await page.goto(path);
    if (isMobile) await page.getByRole("button", { name: /^Filters/ }).click();
    return isMobile ? page.getByRole("dialog", { name: "Filters" }) : page.getByRole("region", { name: "Filters" });
  };
  let panel = await filters("/search?categories=headphones");
  await expect(panel.getByRole("checkbox", { name: /^Wireless/ })).toBeVisible();
  await expect(panel.getByLabel(/^Width/)).toHaveCount(0);
  await expect(panel.getByRole("combobox", { name: "RAM" })).toHaveCount(0);
  panel = await filters("/search?kinds=desk");
  await expect(panel.getByLabel(/^Width/)).toBeVisible();
  await expect(panel.getByRole("checkbox", { name: /^Wireless/ })).toHaveCount(0);

  await panel.getByLabel(/^Width/).fill("120");
  await panel.getByLabel(/^Width/).press("Enter");
  if (isMobile) await page.getByRole("button", { name: /^Show \d+ product/ }).click();
  await expect(page).toHaveURL(/attributes=width_cm%3A%3C%3D120|attributes=width_cm:<=120/);
  const count = await total(page, "interpret=false&kinds=desk&attributes=width_cm:%3C%3D120");
  expect(count).toBeGreaterThan(0);
  await expect(page.getByText(new RegExp(`^${count} desks? match`))).toBeVisible();
});

test("a sentence finds the kind, and its listed values are met", async ({ page }) => {
  await page.goto("/search?q=Bluetooth+speakers");
  await expect(page.getByRole("link", { name: "Remove Speakers" })).toBeVisible();
  const answer = await (await page.request.get("/api/search?q=Bluetooth+speakers")).json();
  expect(answer.total).toBeGreaterThan(0);
  await expect(results(page)).toHaveCount(Math.min(answer.total, 12));
  for (const { product } of answer.items) expect(product.category).toBe("speakers");
});

test("a budget on products with no price is explained, not guessed", async ({ page }) => {
  await page.goto("/search?q=headphones+under+8000");
  await expect(results(page)).toHaveCount(0);
  await expect(page.getByText(/lists? a price, so I can't check your budget/).first()).toBeVisible();
  await page.goto("/products/B07P5LMG21");
  await expect(page.getByText("Price not listed").first()).toBeVisible();
  await expect(page.getByText(/not a current offer/)).toBeVisible();
  await page.getByRole("button", { name: /^Add .* to cart$/ }).first().click();
  await page.getByRole("link", { name: "Cart, 1 item" }).click();
  await expect(page.getByTestId("subtotal")).toHaveText("No prices listed");
  await expect(page.getByRole("main")).not.toContainText("₹0");
});

test("Shoppie keeps to one department until asked to leave it", async ({ page }) => {
  await page.goto("/search");
  await page.getByRole("button", { name: "Ask Shoppie" }).last().click();
  const shoppie = page.getByRole("dialog", { name: "Shoppie" });
  const answers = shoppie.getByText("Where this comes from");
  let count = 0;
  const ask = async (text: string) => {
    await shoppie.getByRole("textbox").fill(text);
    await shoppie.getByRole("button", { name: "Send" }).click();
    await expect(answers).toHaveCount(++count);
  };
  await ask("Show me headphones");
  await expect(page).toHaveURL(/headphones/);
  await ask("Only show products with Bluetooth.");
  await expect(page).toHaveURL(/headphones.*bluetooth/);
  // Its own change is not reported back as someone else's.
  await expect(shoppie.getByText(/Your requirements changed/)).toHaveCount(0);
  await ask("Lightest first");
  await expect(page).toHaveURL(/headphones.*bluetooth.*sort_by=weight_low/);
  await ask("Find a coffee machine for a small kitchen");
  await expect(page).toHaveURL(/coffee-maker/);
  await expect(page).not.toHaveURL(/headphones/);
  await expect(page).not.toHaveURL(/bluetooth/);
});

test("the source and its licence are on every page", async ({ page }) => {
  for (const path of ["/", "/search?categories=rugs", "/products/B07P5LMG21"]) {
    await page.goto(path);
    const footer = page.getByRole("contentinfo");
    await expect(footer.getByRole("link", { name: "Amazon Berkeley Objects" })).toBeVisible();
    await expect(footer.getByRole("link", { name: "CC BY 4.0" })).toHaveAttribute("href", "https://creativecommons.org/licenses/by/4.0/");
    await expect(footer).toContainText("Matthieu Guillaumin");
  }
});
