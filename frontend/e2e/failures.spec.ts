/** The site in front of a backend that is down, slow, broken or empty. Nothing may pass for a result. */
import { spawn, type ChildProcess } from "node:child_process";
import { createServer, type Server, type ServerResponse } from "node:http";

import { expect, test } from "@playwright/test";

const SITE = 3107;
const BACKEND = 8107;
let mode: "down" | "slow" | "html" | "wrong" | "empty" = "down";
let backend: Server;
let site: ChildProcess;

const info = { source: null, is_demonstration: false, samples: 0, products: 0, categories: 0, has_prices: false, source_info: null };
const filters = { brands: [], price_min: null, price_max: null, ram_gb: [], storage_gb: [], water_ratings: [], facets: [], total: 0 };
const noPhones = {
  status: "no_results", message: "No phone matches that search.", filters: [], catalogue_size: 0, total: 0, page: 1, page_size: 12,
  items: [], retrieval_mode: "none", notes: [], interpreter: "rules", clarification: null,
  state: { constraints: { brands_include: [], brands_exclude: [], categories: [], kinds: [], attributes: {} }, preferences: [], sort_by: "recommended", search_text: "", last_results: [] },
};

function reply(path: string, response: ServerResponse) {
  const send = (status: number, body: string, type = "application/json") => response.writeHead(status, { "content-type": type }).end(body);
  if (mode === "down") return send(500, "Traceback: secret");
  if (mode === "slow") return; // never answers
  if (mode === "html") return send(200, "<html>Traceback: secret</html>", "text/html");
  if (mode === "wrong") return send(200, '{"items":"none","surprise":true}');
  if (path.endsWith("/catalogue")) return send(200, JSON.stringify(info));
  if (path.endsWith("/filters")) return send(200, JSON.stringify(filters));
  if (path.endsWith("/categories")) return send(200, "[]");
  if (path.endsWith("/search")) return send(200, JSON.stringify(noPhones));
  if (path.endsWith("/products")) return send(200, '{"items":[],"total":0,"page":1,"page_size":8}');
  if (path.endsWith("/cart")) return send(200, '{"items":[],"item_count":0,"subtotal":0,"subtotal_display":"₹0"}');
  return send(404, '{"error":"not_found","message":"Not found."}');
}

test.describe.configure({ mode: "serial" });

test.beforeAll(async () => {
  backend = createServer((request, response) => reply(new URL(request.url!, "http://x").pathname, response)).listen(BACKEND);
  site = spawn("node", [".next/standalone/server.js"], {
    env: { ...process.env, BACKEND_URL: `http://127.0.0.1:${BACKEND}`, PORT: String(SITE), HOSTNAME: "127.0.0.1" }, stdio: "ignore",
  });
  await expect.poll(() => fetch(`http://127.0.0.1:${SITE}/icon.svg`).then((r) => r.status, () => 0), { timeout: 20_000 }).toBe(200);
});
test.afterAll(() => {
  site?.kill();
  backend?.closeAllConnections();
  backend?.close();
});

for (const broken of ["down", "html", "wrong"] as const) {
  test(`backend ${broken}: every page says so and shows no products`, async ({ page }) => {
    mode = broken;
    const at = (path: string) => page.goto(`http://127.0.0.1:${SITE}${path}`);
    await at("/search?q=5G+phone");
    await expect(page.getByRole("heading", { name: "We couldn't search just now" })).toBeVisible();
    await expect(page.getByRole("article")).toHaveCount(0);
    await at("/");
    await expect(page.getByRole("heading", { name: "We can't show products right now" })).toBeVisible();
    await at("/products/FX001");
    await expect(page.getByRole("heading", { name: "This page didn't load" })).toBeVisible();
    await at("/compare?ids=FX001,FX002");
    await expect(page.getByRole("heading", { name: "We can't compare those" })).toBeVisible();
    await at("/cart");
    await expect(page.getByRole("heading", { name: "We couldn't load your cart" })).toBeVisible();
    await at("/checkout");
    await expect(page.getByRole("heading", { name: "We couldn't load the preview" })).toBeVisible();
    await expect(page.getByText(/Traceback|secret/)).toHaveCount(0);
  });
}

test("the page recovers when the backend does", async ({ page }) => {
  mode = "down";
  await page.goto(`http://127.0.0.1:${SITE}/search?q=5G`);
  mode = "empty";
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("heading", { name: "The shelves are empty" })).toBeVisible();
  await expect(page).toHaveURL(/q=5G/);
  mode = "down";
  await page.goto(`http://127.0.0.1:${SITE}/products/FX001`);
  mode = "empty";
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("heading", { name: "We can't find that page" })).toBeVisible();
});

test("an empty catalogue is described as one", async ({ page }) => {
  mode = "empty";
  await page.goto(`http://127.0.0.1:${SITE}/`);
  await expect(page.getByRole("heading", { name: "The shelves are empty" })).toBeVisible();
  await page.goto(`http://127.0.0.1:${SITE}/search?q=5G`);
  await expect(page.getByRole("heading", { name: "The shelves are empty" })).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(0);
});

test("a backend that never answers is given up on", async ({ page }) => {
  test.setTimeout(60_000);
  mode = "slow";
  await page.goto(`http://127.0.0.1:${SITE}/search?q=5G`, { waitUntil: "commit" });
  await expect(page.getByText("The shop is taking too long to answer.")).toBeVisible({ timeout: 40_000 });
});
