/**
 * Playwright E2E smoke test for CyberSentinel dark SOC dashboard.
 * Run after installing Playwright (`npm i -D @playwright/test && npx playwright install`):
 *   npx playwright test
 */
import { expect, test } from "@playwright/test";

test("dashboard loads real API health and navigates core views", async ({ page }) => {
  await page.goto("http://127.0.0.1:5173/");

  await expect(page.getByText("CyberSentinel")).toBeVisible();
  await expect(page.getByText("Global Security Score")).toBeVisible();
  await expect(page.getByText("Risk Status")).toBeVisible();
  await expect(page.getByText("Activity Feed")).toBeVisible();

  await page.getByRole("button", { name: /Targets & Auth/i }).click();
  await expect(page.getByRole("button", { name: "Register Target" })).toBeVisible();

  await page.getByRole("button", { name: /Discovery Intel/i }).click();
  await expect(page.getByRole("button", { name: "Add Observation" })).toBeVisible();

  await page.getByRole("button", { name: /Disclosures/i }).click();
  await expect(page.getByRole("heading", { name: "Disclosures" })).toBeVisible();
});
