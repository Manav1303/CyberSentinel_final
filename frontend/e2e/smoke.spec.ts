/**
 * Playwright E2E smoke test for CyberSentinel dark SOC dashboard.
 * Run after installing Playwright (`npm i --no-save @playwright/test@1.56.1 && npx playwright install chromium`):
 *   npx playwright test
 */
import { expect, test } from "@playwright/test";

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
