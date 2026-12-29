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

test("five-stage review scores stay local and distinguish full cases from checks", async ({ page }) => {
  const localPreview = process.env.EVALUATION_PREVIEW === "true";
  if (localPreview) {
    await page.route("**/api/v1/**", route => route.abort());
  }
  await page.goto(localPreview ? "http://127.0.0.1:4173/" : "http://127.0.0.1:5173/");
  await page.getByRole("navigation", { name: "Sidebar navigation" })
    .getByRole("button", { name: "Agent Evaluation", exact: true }).click();
  const input = page.getByLabel("Import evaluation scores");
  const ids = Array.from({length:12}, (_,i) => "fresh_" + String(i+1).padStart(2,"0"));
  const cases = ids.map((id,i) => ({
    id, pass: ![3,5,7,9].includes(i+1),
  }));
  const score = {
    model:"gemini-3.1-flash-lite",dataset:"review-holdout",version:1,
    prompt_version:"review-v2",rubric_version:"v1",timestamp:"2026-12-29T00:00:00Z",
    checks:Object.fromEntries(cases.map(({id,pass})=>[id,{
      retrieval:true,analysis:true,validation:true,risk:true,remediation:pass,
    }])),
    diagnostics:Object.fromEntries(cases.map(({id,pass})=>[id,{
      step_string:true,keyword_match:pass,references_match:true,
    }])),
  };
  const uploads: string[] = [];
  page.on("request", req => {
    if (req.postData()?.includes("review-holdout")) uploads.push(req.url());
  });
  const selectFile = (data: unknown) => input.setInputFiles({
    name:"scores.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(data)),
  });
  await selectFile(score);
  await expect(page.getByText("8/12 cases passed every check")).toBeVisible();
  await expect(page.getByText("56/60 checks passed")).toBeVisible();
  await page.getByText("Compare with a baseline").click();
  const baseline = structuredClone(score);
  baseline.checks.fresh_01.retrieval = false;
  const compare = page.getByLabel("Choose baseline scores");
  await compare.setInputFiles({name:"baseline.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(baseline))});
  await expect(page.getByText(/Complete cases \+1.*Passing checks \+1/)).toBeVisible();
  await expect(page.getByText(/Now passing.*fresh_01/)).toBeVisible();
  await compare.setInputFiles({name:"raw.json",mimeType:"application/json",buffer:Buffer.from('{"cases":{}}')});
  await expect(page.getByText(/Choose a complete score file/)).toBeVisible();
  await expect(page.getByText(/Now passing/)).toHaveCount(0);
  await page.getByRole("button",{name:"Remove baseline"}).click();
  const table = page.getByRole("table",{name:"Checks by case and stage"});
  await expect(table.getByRole("rowheader")).toHaveCount(12);
  await page.getByLabel(/Show only cases needing review/).check();
  await expect(table.getByRole("rowheader")).toHaveCount(4);
  await page.getByText("Remediation review (4)",{exact:true}).click();
  const reasons = page.getByRole("listitem").filter({hasText: "Missing keyword"});
  await expect(reasons).toHaveText([3, 5, 7, 9].map(n => `fresh_0${n} \u2014 Missing keyword`));
  await selectFile({cases:{},model:score.model});
  await expect(page.getByText(/This file contains model responses/)).toBeVisible();
  await expect(table).toHaveCount(0);
  await selectFile(score);
  await expect(table.getByRole("rowheader")).toHaveCount(12);
  await page.setViewportSize({width: 375, height: 812});
  await expect(page.getByText("8/12 cases passed every check")).toBeVisible();
  expect(await page.locator("body").evaluate(body => body.scrollWidth)).toBeLessThanOrEqual(375);
  await page.getByRole("button",{name:"Clear results"}).click();
  await expect(table).toHaveCount(0);
  expect(uploads).toEqual([]);
});
