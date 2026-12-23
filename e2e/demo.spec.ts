import { test, expect } from "@playwright/test";

// Run explicitly against the loopback Compose overlay. No route fixtures.
for (const width of [1440, 390]) {
  test(`private Riverside demo at ${width}px`, async ({ page, baseURL }) => {
    const problems: string[] = [];
    page.on("pageerror", (error) => problems.push(error.message));
    page.on("console", (msg) => {
      if (msg.type() === "error") problems.push(msg.text());
    });
    page.on("request", (req) => {
      const url = new URL(req.url());
      if (url.origin !== baseURL || url.pathname.includes("/exports/"))
        problems.push(url.pathname);
    });
    page.on("response", (res) => {
      if (res.status() >= 400) problems.push(res.url());
    });
    const capture = async (name: string) => {
      await expect(page.locator(".service .ready")).toBeVisible();
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
      await page.screenshot({
        path: `../.cache/demo-review/${width}-${name}.png`,
        fullPage: true,
      });
    };
    const click = (name: string) =>
      page.getByRole("button", { name, exact: true }).click();
    const go = (path: string) =>
      page.locator(`nav a[href^="/${path}"]`).click();
    await page.setViewportSize({ width, height: width === 390 ? 844 : 960 });
    await page.goto("/");
    await expect(page.locator("header img")).toBeVisible();
    expect(
      await page
        .locator("header img")
        .evaluate((img: HTMLImageElement) => img.naturalWidth),
    ).toBeGreaterThan(0);
    await expect(page.locator(".detail")).toContainText("Mecca · 44.0 µg/m³");
    await expect(page.locator("[data-pin]")).toHaveCount(6);
    await expect(page.locator(".rank")).toHaveCount(6);
    await expect(page.locator(".bridge")).toContainText("53%");
    await capture("overview");
    await page.locator(".rank").last().click();
    await expect(page.locator("[data-pin][aria-pressed=true]")).toHaveAttribute(
      "aria-label",
      "Lake Elsinore, 20.8",
    );
    await page.getByLabel("Measurement").selectOption("peak");
    await expect(page.locator(".detail")).toContainText("186 µg/m³");
    await page.getByRole("button", { name: "Mecca, 306" }).press("Space");
    await expect(page.locator(".rank").first()).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await click("PM2.5");
    await expect(page.locator(".missing")).toHaveCount(3);
    await expect(page.locator(".rank")).toHaveCount(3);
    await expect(page.locator(".detail")).toContainText("53.9 µg/m³");
    await page.getByLabel("Measurement").selectOption("mean");
    await expect(page.locator(".detail")).toContainText(
      "Mira Loma · 11.60 µg/m³",
    );
    await page.locator(".missing").first().click();
    await expect(page.locator(".detail")).toContainText("Unreported");
    await go("road-dust");
    await page.reload();
    await expect(page).toHaveURL(/road-dust\?pm=fine$/);
    await expect(page.locator(".big")).toHaveText("1,209.89");
    await click("PM10");
    await expect(page.locator(".big")).toHaveText("8,063.58");
    await expect(page.locator(".road")).toHaveCount(4);
    await page.locator(".road").filter({ hasText: "Major" }).click();
    await expect(page.locator("aside h3")).toContainText("Major");
    await capture("roads");
    await page.getByText(/View the four regional totals/).click();
    await expect(page.getByText("Roads within each region")).toBeVisible();
    await expect(page.getByText("MD / MOJ").first()).toBeVisible();
    await go("method");
    await expect(page.locator(".formula")).toContainText("4,289.46");
    await page.getByLabel("Assumption").selectOption("S04");
    await click("10 fewer");
    await expect(page.locator(".tone .big")).toContainText("+");
    await expect(page.locator(".experiment").first()).toContainText("8,063.44");
    await capture("method");
    await go("checks");
    await expect(page.locator(".lead")).toContainText("+0.39%");
    await page.getByText(/four different county totals/).click();
    const totals = page.getByRole("table", { name: "County totals" });
    for (const amount of [
      "8,031.90",
      "8,031.92",
      "8,063.580330",
      "8,063.441886",
    ])
      await expect(totals).toContainText(amount);
    await page.getByText(/Separate worked example/).click();
    await expect(page.getByText(/T13 Major · UNRESOLVED/)).toBeVisible();
    await capture("checks");
    await go("sources");
    await expect(page.getByText(/Downloads are disabled/)).toBeVisible();
    await expect(page.getByText("Download CSV")).toHaveCount(0);
    await expect(
      page.locator('aside a[href*="arb.ca.gov"]').first(),
    ).toBeVisible();
    await page.getByText(/Site records and sampling/).click();
    await expect(page.getByText(/high-wind events/)).toBeVisible();
    await expect(
      page
        .getByRole("table", { name: "All reporting stations" })
        .locator("tbody tr"),
    ).toHaveCount(12);
    await click("Retry check");
    await capture("sources");
    expect(problems).toEqual([]);
  });
}
