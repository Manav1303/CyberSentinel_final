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

test("reviewer can browse targets without admin actions", async ({ page }) => {
  await page.route("**/api/v1/auth/session", route => route.fulfill({
    json: { actor: "Fixture reviewer", role: "reviewer", method: "google" },
    headers: { "Access-Control-Allow-Origin": "http://127.0.0.1:5173" },
  }));
  await page.goto("http://127.0.0.1:5173/");
  const account = page.getByRole("group", { name: "Account access" });
  await expect(account).toContainText("Fixture reviewer", { timeout: 15000 });
  await expect(account).toContainText("Reviewer");
  await page.getByRole("button", { name: /Targets & Auth/i }).click();
  await expect(page.getByText("Canonical URL", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Register Target" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Generate PDF" })).toHaveCount(0);
});

test("local session exposes the role without exposing credentials", async ({ page }) => {
  await page.goto("http://127.0.0.1:5173/");
  const account = page.getByRole("group", { name: "Account access" });
  await expect(account).toContainText("Administrator", { timeout: 15000 });
  await expect(account).toContainText("Local development");
  await expect(page.getByRole("button", { name: "Sign out" })).toHaveCount(0);
});
