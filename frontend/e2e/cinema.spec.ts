/** The dark hero: its camera move by button, key, mouse and finger, and what it costs before anyone asks for it. */
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const open = (page: Page) => page.getByRole("button", { name: "Look closer" });
const controls = (page: Page) => page.getByRole("group", { name: "Camera close-up" });
const at = (page: Page, title: string) => expect(controls(page).getByRole("button", { name: title, exact: true })).toHaveAttribute("aria-current", "step");

/** Counts the close-up and tilt pictures as they are asked for. */
function frames(page: Page): string[] {
  const seen: string[] = [];
  page.on("request", (request) => { if (new URL(request.url()).pathname.startsWith("/cinema/")) seen.push(request.url()); });
  return seen;
}

/** Whether the canvas is showing a picture at its centre. */
const drawn = (page: Page) => page.locator("canvas").evaluate((canvas: HTMLCanvasElement) =>
  canvas.getContext("2d")!.getImageData(canvas.width / 2, canvas.height / 2, 1, 1).data[3]! > 250);

async function middle(page: Page) {
  const box = (await page.locator("canvas").boundingBox())!;
  return { x: box.x + box.width * 0.66, y: box.y + box.height * 0.5 };
}

async function swipe(page: Page, across: number, down: number) {
  const { x, y } = await middle(page);
  const touch = await page.context().newCDPSession(page);
  await touch.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y }] });
  for (let step = 1; step <= 10; step += 1) {
    await touch.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: x + (across * step) / 10, y: y + (down * step) / 10 }] });
  }
  await touch.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
}

test("the buttons walk in to the lens and back to the whole phone", async ({ page }) => {
  const seen = frames(page);
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  expect(seen).toEqual([]);

  await open(page).click();
  await at(page, "The camera");
  await expect(controls(page).getByRole("button", { name: "Move closer" })).toBeFocused();
  await expect.poll(() => drawn(page)).toBe(true);
  await controls(page).getByRole("button", { name: "Move closer" }).click();
  await at(page, "The rings");
  await controls(page).getByRole("button", { name: "Move closer" }).click();
  await at(page, "The glass");
  await controls(page).getByRole("button", { name: "Return to the whole phone" }).click();
  await expect(open(page)).toBeFocused();
  await expect.poll(() => drawn(page)).toBe(false);
  await expect(page.getByLabel("Describe the phone you need")).toBeVisible();
});

test("arrow keys move and Escape leaves", async ({ page, isMobile }) => {
  test.skip(isMobile, "A phone has no arrow keys.");
  await page.goto("/");
  await open(page).focus();
  await page.keyboard.press("Enter");
  await at(page, "The camera");
  await page.keyboard.press("ArrowRight");
  await at(page, "The rings");
  await page.keyboard.press("ArrowLeft");
  await at(page, "The camera");
  await page.keyboard.press("End");
  await at(page, "The glass");
  await page.keyboard.press("Escape");
  await expect(open(page)).toBeFocused();
  await expect(controls(page)).toBeHidden();
});

test("dragging with a mouse moves the camera and lets go at a stop", async ({ page, isMobile }) => {
  test.skip(isMobile, "See the swipe test.");
  await page.goto("/");
  const { x, y } = await middle(page);
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x - 420, y, { steps: 12 });
  await page.mouse.up();
  await at(page, "The camera");
  await expect(controls(page).getByRole("button", { name: "Move closer" })).not.toBeFocused();
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 420, y, { steps: 12 });
  await page.mouse.up();
  await expect(open(page)).toBeVisible();
});

test("a sideways swipe moves the camera and a vertical one scrolls the page", async ({ page, isMobile }) => {
  test.skip(!isMobile, "See the mouse test.");
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  await swipe(page, -170, 6);
  await at(page, "The camera");
  await expect.poll(() => drawn(page)).toBe(true);
  // The search stays usable below the picture throughout.
  await expect(page.getByLabel("Describe the phone you need")).toBeVisible();
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  await swipe(page, 4, -200);
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(50);
  await at(page, "The camera");
});

test("the phone turns with the pointer and settles when it leaves", async ({ page, isMobile }) => {
  test.skip(isMobile, "Nothing depends on a pointer on a phone.");
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  const hero = page.getByRole("region", { name: "Find a phone" });
  await page.mouse.move(1100, 300);
  await page.mouse.move(1150, 320);
  await expect(hero).toHaveAttribute("data-turned", "");
  await page.mouse.move(640, 5);
  await expect(hero).not.toHaveAttribute("data-turned", "");
});

test("with reduced motion it shows still close-ups and nothing else", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const seen = frames(page);
  await page.goto("/");
  await page.mouse.move(300, 300);
  await page.mouse.move(350, 320);
  await open(page).click();
  await at(page, "The camera");
  await expect.poll(() => drawn(page)).toBe(true);
  await controls(page).getByRole("button", { name: "The glass" }).click();
  await at(page, "The glass");
  await page.waitForLoadState("networkidle");
  expect(seen).toHaveLength(4);
});

test("if the close-ups can't load the hero stays and says so", async ({ page }) => {
  await page.route("**/cinema/**", (route) => route.abort());
  await page.goto("/");
  await open(page).click();
  await expect(page.getByText("The close-ups didn’t load. Please try again.")).toBeVisible();
  await expect(page.getByLabel("Describe the phone you need")).toBeVisible();
  await page.unroute("**/cinema/**");
  await open(page).click();
  await at(page, "The camera");
});

test("the close-up is accessible", async ({ page }) => {
  await page.goto("/");
  await open(page).click();
  await at(page, "The camera");
  await expect.poll(() => drawn(page)).toBe(true);
  const report = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(report.violations.map((item) => `${item.id}: ${item.nodes[0]?.html}`)).toEqual([]);
});
