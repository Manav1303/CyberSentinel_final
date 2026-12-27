// Run npm ci and npx playwright install chromium before local tests.
import { expect, test } from "@playwright/test";

if (process.env.DASHBOARD_BROWSER === "chrome") {
  test.use({ channel: "chrome" });
}

test("dashboard loads real API health and navigates core views", async ({ page }) => {
  await page.goto("http://127.0.0.1:5173/");

  await expect(page.getByText("API & DB Online", { exact: true })).toBeVisible({ timeout: 15000 });
  await expect(page.getByText("Global Security Score")).toBeVisible();
  await expect(page.getByText("Risk Status")).toBeVisible();
  await expect(page.getByText("Activity Feed", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: /Targets & Auth/i }).click();
  await expect(page.getByRole("button", { name: "Register Target" })).toBeVisible();

  await page.getByRole("button", { name: /Attack Catalog/i }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Attack Catalog" })).toBeVisible();

  await page.getByRole("button", { name: /Disclosures/i }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Disclosures" })).toBeVisible();
});

test("mobile reports navigation identifies the current view", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("http://127.0.0.1:5173/");
  const nav = page.getByRole("navigation", { name: "Mobile navigation" });
  const reports = nav.getByRole("button", { name: "Reports", exact: true });
  await reports.click();
  await expect(reports).toHaveAttribute("aria-current", "page");
  await expect(nav.locator('[aria-current="page"]')).toHaveCount(1);
  expect((await reports.boundingBox())?.height).toBeGreaterThanOrEqual(44);
});
