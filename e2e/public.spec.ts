import { test as base, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { createHash } from "node:crypto";

// Explicit loopback review only. Never send a request to a provider.
const test = base.extend<{ guard: void }>({
  guard: [
    async ({ page, request, baseURL }, use) => {
      const config = await request.head("/runtime.json", { maxRedirects: 0 });
      expect(config.status(), "Use a keyless preview").toBe(404);
      expect(config.headers()["cache-control"]).toBe("no-store");
      const errors: string[] = [];
      page.on("pageerror", (e) => errors.push(e.name));
      page.on("download", () => errors.push("download"));
      await page.route("**/*", (r) => {
        const url = new URL(r.request().url());
        if (
          url.origin !== baseURL ||
          /^\/(api|health|ready|exports)(\/|$)/.test(url.pathname)
        ) {
          errors.push("unexpected destination");
          return r.abort();
        }
        return r.continue();
      });
      await use();
      expect(errors).toEqual([]);
    },
    { auto: true },
  ],
});

test("only selected data, license notices, local workers and public routes are served", async ({
  request,
}) => {
  for (const path of [
    "/api",
    "/api/v1/inventory/status",
    "/api/v1/monitoring/stations",
    "/api/v1/exports/inventory.json",
    "/api/v1/exports/inventory.csv",
    "/api/v1/inventory/cells",
    "/health",
    "/ready",
    "/exports/inventory.csv",
    "/.env",
    "/.git/config",
    "/assets/.env",
    "/arc-assets/.env.local",
    "/manifest.json",
    "/review/candidate.json",
    "/data/demo/monitoring.json",
    "/data/published/review-" + process.env.CEII_PUBLIC_SHA256 + ".json",
    "/missing.json",
    "/assets/missing.js",
    "/unknown",
  ]) {
    const response = await request.get(path);
    expect(response.status(), path).toBe(404);
    expect(await response.text()).not.toContain('id="root"');
  }
  for (const file of ["esri", "fraunces", "dm-sans"])
    expect((await request.get("/" + file + "-license.txt")).status()).toBe(200);
  for (const file of [
    "core/workers/RemoteClient.js",
    "libs/pdfjs/pdf.worker.mjs",
  ]) {
    const worker = await request.get("/arc-assets/esri/" + file);
    expect(worker.headers()["content-type"]).toContain("javascript");
  }
  const file = await request.get("/snapshot.json");
  expect(file.status()).toBe(200);
  expect(file.headers()["cache-control"]).toBe("no-store");
  expect(file.headers()["content-type"]).toContain("application/json");
  expect(
    createHash("sha256")
      .update(await file.body())
      .digest("hex"),
  ).toEqual(process.env.CEII_PUBLIC_SHA256);
  const html = await request.get("/");
  expect(html.headers()["referrer-policy"]).toBe(
    "strict-origin-when-cross-origin",
  );
  const entry = (await html.text()).match(
    /src="(\/assets\/index-[^"]+\.js)"/,
  )![1];
  const js = await (await request.get(entry)).text();
  for (const raw of [js, await file.text()]) {
    expect(
      /\/api\/v1|\/health|\/ready|publication_authorized|private_demo|local_preview|county_sha256|Inventory-Version|Monitoring-Version|\/home\/clu|CEII_LEAK_SENTINEL|(?:AAPK|AAT)[a-zA-Z0-9._-]{60,}/.test(
        raw,
      ),
    ).toBe(false);
  }
});

for (const width of [1440, 375]) {
  test(`five Riverside views, keyboard and keyless recovery at ${width}px`, async ({
    page,
  }) => {
    const click = (name: string) =>
      page.getByRole("button", { name, exact: true }).click();
    const go = async (path: string) => {
      await page.locator(`nav a[href^="/${path}"]`).click();
      await expect(page.locator("main")).toBeFocused();
      await page.reload();
      await expect(page.locator("h1")).toBeVisible();
    };
    const capture = async (name: string) => {
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
      await page.screenshot({
        path: `../.cache/public-review/${width}-${name}.png`,
        fullPage: true,
      });
    };
    let optIn = 0;
    page.on("request", (req) => {
      if (/\/(runtime\.json|arc-|assets\/arc-)/.test(req.url())) optIn++;
    });
    await page.setViewportSize({ width, height: width === 375 ? 812 : 960 });
    await page.goto("/");
    await page.reload();
    await expect(page.locator(".rank")).toHaveCount(6);
    await expect(page.locator("[data-pin]")).toHaveCount(6);
    await expect(page.locator(".service")).toHaveCount(0);
    expect(
      await page
        .locator("header img")
        .evaluate((img: HTMLImageElement) => img.naturalWidth),
    ).toBeGreaterThan(0);
    expect(optIn).toBe(0);
    await capture("overview");
    await page.getByRole("button", { name: /^Banning,/ }).press("Enter");
    await expect(page.locator(".detail")).toContainText("58 days");
    await expect(page.locator(".rank[aria-pressed=true]")).toContainText(
      "Banning",
    );
    await page.getByLabel("Measurement").selectOption("peak");
    await click("PM2.5");
    await expect(page.locator(".rank")).toHaveCount(3);
    await expect(page.locator(".missing")).toHaveCount(3);
    await expect(page.locator(".missing")).toHaveText([
      /Lake Elsinore/,
      /Banning/,
      /Mecca/,
    ]);
    await expect(page.locator(".detail")).toContainText("Selected");
    await page.reload();
    await expect(page.getByLabel("Measurement")).toHaveValue("peak");
    await expect(page.locator(".rank")).toHaveCount(3);
    await page.locator(".missing").filter({ hasText: "Mecca" }).press("Space");
    await expect(page.locator(".detail")).toContainText("Unreported");
    await expect(page.locator("[data-pin][aria-pressed=true]")).toHaveAttribute(
      "aria-label",
      "Mecca, unreported",
    );
    await page.getByText(/Explore in ArcGIS/).click();
    await expect(page.getByRole("alert")).toContainText("local locator");
    await click("Retry ArcGIS");
    await expect(page.getByRole("alert")).toBeVisible();
    await click("Full county");
    await click("Zoom in");
    await click("Reset extent");
    await expect(page.locator(".detail")).toContainText("Mecca");
    expect(
      (await new AxeBuilder({ page }).analyze()).violations.map((v) => v.id),
    ).toEqual([]);
    await page.getByText(/Site info/).click();
    await expect(page.getByText(/Selected monitor/)).toContainText("AQS 06065");
    await go("road-dust");
    await expect(page).toHaveURL(/road-dust\?pm=fine$/);
    await expect(page.locator(".big")).toHaveText("1,209.89");
    await click("PM10");
    await expect(page.locator(".big")).toHaveText("8,063.58");
    await expect(page.locator("h1")).toContainText("7% of travel, 53.2%");
    await expect(page.locator(".road")).toHaveCount(4);
    await page.locator(".road").filter({ hasText: "Freeway" }).click();
    await expect(page.locator("aside h3")).toContainText("Freeway");
    await expect(page.locator("main")).not.toContainText("road cells");
    await capture("roads");
    await go("method");
    await expect(page.locator(".formula")).toContainText("4,289.46");
    await expect(page.locator(".experiment").first()).toContainText("8,063.44");
    await page.getByLabel("Assumption").selectOption("S04");
    await click("10 fewer");
    await expect(page.locator(".tone .big")).toContainText("+");
    await capture("method");
    await go("checks");
    await expect(page.locator(".lead")).toContainText("+0.3944%");
    await expect(page.locator(".delta").first()).toContainText("-14.63%");
    await expect(page.locator(".delta").nth(1)).toContainText("+19.77%");
    await expect(page.locator(".sub").first()).toContainText(
      "8,063.580330 estimated vs. 8,031.90",
    );
    await capture("checks");
    await click("PM2.5");
    await expect(page.locator(".lead")).toContainText("+0.3941%");
    await expect(page.locator(".sub").first()).toContainText(
      "1,209.889787 estimated vs. 1,205.14",
    );
    await page.getByText(/What remains unresolved/).click();
    await expect(page.getByText(/separate El Dorado/)).toBeVisible();
    await go("sources");
    await expect(page.getByText(/Note g/)).toBeVisible();
    await expect(page.getByText(/Note i/)).toBeVisible();
    await expect(page.locator("main")).not.toContainText(
      /Download|private|SHA-256|Dataset/,
    );
    await capture("sources");
  });
}

test("missing, malformed and out-of-scope data fail closed before retry", async ({
  page,
}) => {
  await page.route("**/snapshot.json", (r) => r.fulfill({ status: 404 }), {
    times: 1,
  });
  await page.goto("/method");
  const retry = page.getByText("Retry data");
  await expect(retry).toBeVisible();
  const original = await (await page.request.get("/snapshot.json")).json();
  for (const change of [
    { year: 2024 },
    { manifest: "private" },
    { local_pm10_lb_per_million_vmt: "1" },
    { estimates: null },
    {
      monitoring: {
        ...original.monitoring,
        sites: original.monitoring.sites.map((site: object) => ({
          ...site,
          datum: "private",
        })),
      },
    },
    {
      engineering_pm10: original.engineering_pm10.map((row: object) => ({
        ...row,
        parameter_unit: "days/year",
      })),
    },
  ]) {
    await page.route(
      "**/snapshot.json",
      (r) => r.fulfill({ json: { ...original, ...change } }),
      { times: 1 },
    );
    await retry.click();
    await expect(page.getByText(/missing or invalid/)).toBeVisible();
    await expect(page.locator(".formula")).toHaveCount(0);
  }
  await retry.click();
  await expect(page.locator(".formula")).toBeVisible();
});

for (const width of [1440, 375])
  test(`opt-in mock links the map and list and recovers from failures at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: width === 375 ? 812 : 960 });
    await page.goto("/?metric=peak");
    const start = () =>
      page
        .getByRole("button", { name: /Explore in ArcGIS|Retry ArcGIS/ })
        .click();
    const fallback = async () => {
      await expect(page.getByRole("alert")).toBeVisible();
      await expect(page.locator("[data-pin]")).toHaveCount(6);
      await expect(page.locator(".rank")).toHaveCount(6);
    };
    for (const json of [
      { arcgisApiKey: 42 },
      { arcgisApiKey: "invalid" },
      { arcgisApiKey: "x".repeat(48), extra: "invalid" },
    ]) {
      await page.route("**/runtime.json", (r) => r.fulfill({ json }), {
        times: 1,
      });
      await start();
      await fallback();
    }
    await page.route(
      "**/runtime.json",
      (r) => r.abort("internetdisconnected"),
      {
        times: 1,
      },
    );
    await start();
    await fallback();
    await page.route("**/runtime.json", (r) =>
      r.fulfill({ json: { arcgisApiKey: "x".repeat(48) } }),
    );
    // Keep the installed SDK, worker assets, MapView and FeatureLayer. Only the
    // provider responses are synthetic. Never forward an authenticated URL.
    let denied = true;
    const styles = new Set<string>();
    await page.route("https://basemapstyles-api.arcgis.com/**", async (r) => {
      const req = r.request();
      const url = new URL(req.url());
      expect(req.headers().referer).toBe("http://127.0.0.1:18081/");
      expect(url.searchParams.get("token") === "x".repeat(48)).toBeTruthy();
      styles.add(url.pathname);
      const headers = { "Access-Control-Allow-Origin": "*" };
      if (denied)
        return r.fulfill({
          status: 403,
          headers,
          json: { error: { code: 403, message: "Denied" } },
        });
      await r.fulfill({
        headers,
        json: url.pathname.endsWith("/self")
          ? {}
          : {
              baseMap: { title: "Test map", baseMapLayers: [] },
              spatialReference: { wkid: 3857 },
            },
      });
    });
    await start();
    await fallback();
    denied = false;
    await start();
    const host = page.locator(".arcHost");
    await expect(host.locator("canvas").first()).toBeVisible({
      timeout: 10000,
    });
    await expect(page.locator(".arcTools")).toBeVisible({ timeout: 10000 });
    expect(
      [...styles].some((x) => x.endsWith("/webmaps/arcgis/light-gray")),
    ).toBeTruthy();
    await expect(host.getByText(/Esri/i).first()).toBeVisible();
    // Project one generalized point into the initial Web Mercator extent.
    const position = await host.evaluate(async (el) => {
      const {
        monitoring: { sites },
      } = await (await fetch("/snapshot.json")).json();
      const site = sites.find(
        (s: { name: string }) => s.name === "Palm Springs",
      );
      const y = (lat: number) =>
        (Math.asinh(Math.tan((lat * Math.PI) / 180)) * 180) / Math.PI;
      const scale = Math.min(
        el.clientWidth / 1.78,
        el.clientHeight / (y(34.15) - y(33.42)),
      );
      return {
        x: el.clientWidth / 2 + (+site.lon + (117.68 + 115.9) / 2) * scale,
        y:
          el.clientHeight / 2 -
          (y(+site.lat) - (y(34.15) + y(33.42)) / 2) * scale,
      };
    });
    await host.click({ position });
    await expect(page.locator(".rank[aria-pressed=true]")).toContainText(
      "Palm Springs",
    );
    await page.locator(".rank").filter({ hasText: "Banning" }).click();
    await expect(page.locator(".detail")).toContainText("Banning");
    await page.getByLabel("Zoom in").click();
    await page.getByText("Reset extent").click();
    await host.locator("canvas").first().dispatchEvent("webglcontextlost");
    await fallback();
    await expect(page.locator(".detail")).toContainText("Banning");
  });
