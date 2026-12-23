import { test, expect } from "./fixtures";
import AxeBuilder from "@axe-core/playwright";

test("production assets and real PostgreSQL readiness", async ({ page }) => {
  const assets = new Set<string>();
  page.on("response", (response) => {
    if (response.status() === 200)
      assets.add(response.headers()["content-type"].split(";")[0]);
  });
  const response = page.waitForResponse("http://127.0.0.1:8000/ready");
  await page.goto("/");
  expect((await response).status()).toBe(200);
  await expect(page.getByRole("status")).toHaveText(
    "API live · Database ready",
  );
  expect(assets.has("text/css")).toBeTruthy();
  expect([...assets].some((type) => type.includes("javascript"))).toBeTruthy();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({ path: "test-results/desktop.png", fullPage: true });
});

test("controlled 503 and keyboard recovery", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.route(
    "**/ready",
    (route) => route.fulfill({ status: 503, json: { status: "unavailable" } }),
    { times: 1 },
  );
  await page.goto("/");
  await expect(page.getByRole("status")).toContainText("Database unavailable");
  const retry = page.getByRole("button", { name: "Retry check" });
  for (
    let i = 0;
    i < 20 && !(await retry.evaluate((el) => el === document.activeElement));
    i++
  )
    await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Retry check" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("status")).toContainText("Database ready");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  );
});
