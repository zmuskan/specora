import { defineConfig, devices } from "@playwright/test";

// Set BASE_URL to test a site that is already running somewhere else.
const baseURL = process.env.BASE_URL || "http://localhost:3000";
const executablePath = process.env.CHROMIUM_PATH || undefined;

// Needs the API on BACKEND_URL with the made-up test catalogue imported, and `npm run build` done.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  workers: 2,
  forbidOnly: !!process.env.CI,
  reporter: "list",
  use: { baseURL, launchOptions: { executablePath } },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone", testIgnore: "failures.spec.ts", use: { ...devices["Pixel 7"] } },
  ],
  webServer: {
    command: "npm run start",
    url: baseURL,
    reuseExistingServer: !process.env.CI,
  },
});
