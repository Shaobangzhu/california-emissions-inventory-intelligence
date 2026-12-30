import { test as base, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFile } from "node:fs/promises";
import { homedir } from "node:os";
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
    let runtime = 0;
    let assets = 0;
    page.on("request", (req) => {
      if (req.url().endsWith("/runtime.json")) runtime++;
      if (
        /arc-assets|assets\/(arc-|SceneView-|terrain-|ceii-wind-)/.test(
          req.url(),
        )
      )
        assets++;
    });
    await page.setViewportSize({ width, height: width === 375 ? 812 : 960 });
    await page.goto("/");
    await expect(page.getByRole("alert")).toContainText("3D");
    await page.reload();
    await expect(page.getByRole("alert")).toContainText("3D");
    await expect(page.locator(".rank")).toHaveCount(6);
    await expect(page.locator("[data-pin]")).toHaveCount(6);
    await expect(page.locator(".service")).toHaveCount(0);
    expect(
      await page
        .locator("header img")
        .evaluate((img: HTMLImageElement) => img.naturalWidth),
    ).toBeGreaterThan(0);
    expect([runtime, assets]).toEqual([2, 0]);
    await expect(page.locator(".rank")).toHaveText([
      "Mecca44.0",
      "Mira Loma42.7",
      "Rubidoux32.7",
      "Palm Springs22.8",
      "Banning21.8",
      "Lake Elsinore20.8",
    ]);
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
    await expect(page.locator(".rank")).toHaveText([
      "Mira Loma53.9",
      "Rubidoux48.7",
      "Palm Springs26.2",
    ]);
    await expect(page.locator(".stationHaze")).toHaveCount(3);
    await click("View in 2D");
    await expect(page.getByRole("alert")).toContainText("local locator");
    await click("Retry 2D");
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
    expect([runtime, assets]).toEqual([5, 0]);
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
  test(`ArcGIS 2D links the map and list and recovers from failures at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: width === 375 ? 812 : 960 });
    let scenes = 0;
    page.on("request", (request) => {
      if (
        /^\/assets\/(SceneView|terrain)-/.test(new URL(request.url()).pathname)
      )
        scenes++;
    });
    const start = () =>
      page.getByRole("button", { name: /View in 2D|Retry 2D/ }).click();
    const fallback = async () => {
      await expect(page.getByRole("alert")).toBeVisible();
      await expect(page.locator("[data-pin]")).toHaveCount(6);
      await expect(page.locator(".rank")).toHaveCount(6);
    };
    await page.route(
      "**/runtime.json",
      (r) => r.fulfill({ json: { arcgisApiKey: 42 } }),
      { times: 1 },
    );
    await page.goto("/?metric=peak");
    await fallback();
    await expect(page.getByLabel("Measurement")).toHaveValue("peak");
    for (const json of [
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
    expect(scenes).toBe(0);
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

test("other routes avoid map requests and a slow public configuration leaves analysis usable", async ({
  page,
}) => {
  let runtime = 0;
  let assets = 0;
  page.on("request", (req) => {
    if (
      /arc-assets|assets\/(arc-|SceneView-|terrain-|ceii-wind-)/.test(req.url())
    )
      assets++;
  });
  const pending = Promise.withResolvers<void>();
  await page.route("**/runtime.json", async (route) => {
    runtime++;
    await pending.promise;
    await route.fulfill({ json: { arcgisApiKey: "x".repeat(48) } });
  });
  for (const path of ["/road-dust", "/method", "/checks", "/sources"]) {
    await page.goto(path);
    await expect(page.locator("h1")).toBeVisible();
  }
  expect([runtime, assets]).toEqual([0, 0]);
  await page.goto("/?pm=fine&metric=peak");
  await expect(page.getByText("Loading 3D terrain…")).toBeVisible();
  await expect(page.locator("h1")).toContainText("Mira Loma");
  await expect(page.locator(".rank")).toHaveCount(3);
  await expect(page.getByLabel("Measurement")).toHaveValue("peak");
  await expect(page.getByRole("button", { name: /^Mira Loma,/ })).toHaveCount(
    0,
  );
  await page.locator(".rank").last().click();
  await expect(page.getByRole("alert")).toContainText("3D", { timeout: 8000 });
  pending.resolve();
  await expect(
    page.getByRole("button", { name: "Palm Springs, 26.2" }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("button", { name: "Retry 3D" })).toBeVisible();
  expect([runtime, assets]).toEqual([1, 0]);
});

test("a failed SDK import restores the locator without requesting wind", async ({
  page,
}) => {
  let imports = 0;
  let runtime = 0;
  let wind = 0;
  await page.route("**/runtime.json", (r) => {
    runtime++;
    return r.fulfill({ json: { arcgisApiKey: "x".repeat(48) } });
  });
  await page.route("**/assets/arc-*.js", (r) => {
    imports++;
    return r.fulfill({
      contentType: "application/javascript",
      body: 'throw new Error("SDK unavailable")',
    });
  });
  await page.route("**/assets/ceii-wind-*.json", (r) => {
    wind++;
    return r.abort();
  });
  await page.goto("/?pm=fine");
  await expect(page.getByRole("alert")).toContainText("local locator");
  await expect(page.locator(".rank")).toHaveCount(3);
  await expect(page.locator("[data-pin]")).toHaveCount(6);
  expect([runtime, imports, wind]).toEqual([1, 1, 0]);
});

// Synthetic LERC v1. Use constant columns for the original step across sea
// level, or constant rows for a triangular ridge south of the test station.
function elevationTile(level: number, column: number, ridgeRow?: number) {
  const ridge = ridgeRow !== undefined;
  const tile = Buffer.alloc(66 + 5 * 257);
  tile.write("CntZImage ");
  tile.writeUInt32LE(11, 10);
  tile.writeUInt32LE(8, 14);
  tile.writeUInt32LE(257, 18);
  tile.writeUInt32LE(257, 22);
  tile.writeDoubleLE(0.1, 26);
  tile.writeFloatLE(1, 46);
  tile.writeUInt32LE(ridge ? 256 : 1, 50);
  tile.writeUInt32LE(ridge ? 1 : 256, 54);
  tile.writeUInt32LE(5 * 257, 58);
  let maximum = -Infinity;
  for (let i = 0; i <= 256; i++) {
    const fraction = ((ridgeRow ?? column) + i / 256) / 2 ** level;
    let sample = fraction < 45 / 256 ? 100 : -49;
    if (ridge) {
      const lat =
        (Math.atan(Math.sinh(Math.PI * (1 - 2 * fraction))) * 180) / Math.PI;
      sample = 100 + 1050 * Math.max(0, 1 - Math.abs(lat - 33.865) / 0.012);
    }
    maximum = Math.max(maximum, sample);
    tile[66 + 5 * i] = 3;
    tile.writeFloatLE(sample, 67 + 5 * i);
  }
  tile.writeFloatLE(maximum, 62);
  return tile;
}

for (const width of [1440, 375, 1920]) {
  test(`automatic SceneView, wind, focus, attribution and recovery at ${width}px`, async ({
    page,
  }) => {
    const ridge = width === 1920;
    test.setTimeout(120000);
    const viewport = {
      width,
      height: ridge ? 950 : width === 375 ? 812 : 960,
    };
    await page.setViewportSize(viewport);
    await page.emulateMedia({ reducedMotion: "reduce" });
    const headers = { "Access-Control-Allow-Origin": "*" };
    let runtime = 0;
    let windRequests = 0;
    const digest =
      "e1132575c945d30d54c4fb6a786c86893173abf078767d688bae1a25b6b416ea";
    const wind = await readFile(
      homedir() + "/.cache/ceii-wind/" + digest + ".json",
    );
    expect(createHash("sha256").update(wind).digest("hex")).toBe(digest);
    await page.route("**/assets/ceii-wind-20231030T15Z.json", (route) => {
      windRequests++;
      // Corrupt the first field after mobile terrain recovery.
      if (width === 375 && windRequests === 2)
        return route.fulfill({ json: {} });
      return route.fulfill({ contentType: "application/json", body: wind });
    });
    let tiles = 0;
    let scenePath = "";
    let topographic = false;
    page.on("request", (request) => {
      const path = new URL(request.url()).pathname;
      if (path.startsWith("/assets/SceneView-")) scenePath = path;
      if (path.endsWith("/webmaps/arcgis/topographic/base")) topographic = true;
    });
    let denied = false;
    await page.route("**/runtime.json", (r) => {
      runtime++;
      return r.fulfill({ json: { arcgisApiKey: "x".repeat(48) } });
    });
    await page.route("https://basemapstyles-api.arcgis.com/**", (r) =>
      r.fulfill({
        headers,
        json: new URL(r.request().url()).pathname.endsWith("/self")
          ? {}
          : {
              baseMap: { title: "Test map", baseMapLayers: [] },
              spatialReference: { wkid: 3857 },
            },
      }),
    );
    const z = 20037508.342787;
    const spatialReference = { wkid: 102100, latestWkid: 3857 };
    await page.route("https://elevation3d.arcgis.com/**", (r) => {
      const url = new URL(r.request().url());
      expect(url.searchParams.has("token")).toBe(false);
      if (url.pathname.includes("/tile/")) {
        tiles++;
        if (denied)
          return r.fulfill({
            status: 403,
            headers,
            json: { error: { code: 403, message: "Denied" } },
          });
        const [level, row, column] = url.pathname
          .split("/tile/")[1]
          .split("/")
          .map(Number);
        return r.fulfill({
          headers,
          contentType: "application/octet-stream",
          body: elevationTile(level, column, ridge ? row : undefined),
        });
      }
      return r.fulfill({
        headers,
        json: {
          currentVersion: 11,
          serviceDataType: "esriImageServiceDataTypeElevation",
          capabilities: "Image,TilesOnly",
          copyrightText: "Test terrain",
          pixelType: "F32",
          bandCount: 1,
          spatialReference,
          fullExtent: {
            xmin: -z,
            xmax: z,
            ymin: -z,
            ymax: z,
            spatialReference,
          },
          tileInfo: {
            rows: 256,
            cols: 256,
            dpi: 96,
            format: "LERC",
            origin: { x: -z, y: z },
            spatialReference,
            lods: Array.from({ length: 13 }, (_, level) => ({
              level,
              resolution: z / 128 / 2 ** level,
              scale: 591657527.591555 / 2 ** level,
            })),
          },
        },
      });
    });
    const button = (name: string) =>
      page.getByRole("button", { name, exact: true });
    const toggle = button("Santa Ana Winds");
    const pins = page.locator("[data-pin]");
    const haze = page.locator(".stationHaze");
    const note = page.getByText(
      "Terrain vertically exaggerated 6× for visualization.",
    );
    await page.goto("/");
    await expect(page.locator(".rank")).toHaveCount(6);
    const readings = await page.locator(".rank").allTextContents();
    await expect(button("View in 2D")).toHaveCSS("animation-name", "none");
    await expect(button("Station haze")).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await expect(toggle).toHaveAttribute("aria-pressed", "true");
    await expect(button("Expand map")).toHaveAttribute(
      "aria-expanded",
      "false",
    );
    if (ridge) await button("Expand map").click();
    await expect(button("Reset north")).toBeVisible({ timeout: 30000 });
    await expect(note).toBeVisible();
    await expect(page.locator(".windBase").first()).toBeVisible({
      timeout: 10000,
    });
    await expect(page.locator(".windPulse").first()).toHaveCSS(
      "animation-name",
      "none",
    );
    await expect(page.locator(".stationHaze > g").first()).toHaveCSS(
      "transition-duration",
      "0s",
    );
    await expect(page.locator(".windNote")).toContainText(
      "2023 station statistics do not describe this hour.",
    );
    expect(windRequests).toBe(1);
    const controls = page.locator(
      ".toolbar button, .toolbar select, .mapActions button",
    );
    expect(
      await controls.evaluateAll((elements) => {
        const boxes = elements.map((el) => el.getBoundingClientRect());
        return boxes.every(
          (a, i) =>
            a.left >= 0 &&
            a.right <= innerWidth &&
            a.width > 0 &&
            a.height > 0 &&
            elements[i].scrollWidth <= elements[i].clientWidth &&
            boxes
              .slice(i + 1)
              .every(
                (b) =>
                  a.right <= b.left ||
                  b.right <= a.left ||
                  a.bottom <= b.top ||
                  b.bottom <= a.top,
              ),
        );
      }),
    ).toBe(true);
    expect(await page.locator(".rank").allTextContents()).toEqual(readings);
    await expect(
      page.locator(".arcHost").getByText(/Esri/i).first(),
    ).toBeVisible();
    await expect(page.locator(".arcHost")).toContainText("Test terrain");
    expect(topographic).toBe(true);
    await expect(page.getByText("Test terrain", { exact: false })).toHaveCount(
      1,
    );
    await expect(page.locator(".arcTools")).toHaveCount(1);
    await expect(pins).toHaveCount(6);
    expect(tiles).toBeGreaterThan(0);
    // Inspect the active SDK view through its public registry, without a test
    // hook in the app. Project the snapshot locations independently of arc.ts.
    const sites: { aqs: string; name: string; lat: string; lon: string }[] = (
      await (await page.request.get("/snapshot.json")).json()
    ).monitoring.sites;
    const checkSurface = (visible = sites) =>
      expect
        .poll(() =>
          page.evaluate(
            async ({ scenePath, sites }) => {
              const { default: SceneView } = await import(scenePath);
              const view = SceneView.views.at(0);
              const ground = view.map.ground.layers;
              const samples = sites.map(({ aqs, lat, lon }) => {
                const point = view.center.clone();
                point.longitude = +lon;
                point.latitude = +lat;
                const anchor =
                  view.groundView.elevationSampler.queryElevation(point);
                const screen = view.toScreen(anchor);
                const dot = document.querySelector(
                  `[data-pin="${aqs}"] circle:not([fill=none])`,
                );
                const leader = Array.from(
                  document.querySelectorAll<SVGLineElement>(".overlay line"),
                ).find(
                  (line) =>
                    Math.hypot(
                      line.x1.baseVal.value - screen.x,
                      line.y1.baseVal.value - screen.y,
                    ) < 1,
                );
                const badge = dot?.parentElement
                  ?.querySelector("rect")
                  ?.getBBox();
                return {
                  z: Math.round(anchor.z),
                  connected:
                    !!leader &&
                    !!badge &&
                    Math.abs(
                      leader.x2.baseVal.value - badge.x - badge.width / 2,
                    ) < 1 &&
                    Math.abs(
                      leader.y2.baseVal.value - badge.y - badge.height / 2,
                    ) < 1,
                  aligned:
                    !!dot &&
                    Math.hypot(
                      Number(dot.getAttribute("cx")) - screen.x,
                      Number(dot.getAttribute("cy")) - screen.y,
                    ) < 1,
                };
              });
              return {
                count: ground.length,
                type: ground.at(0).type,
                samples,
                ready:
                  view.stationary &&
                  !view.groundView.updating &&
                  view.width === view.container.clientWidth &&
                  view.height === view.container.clientHeight,
              };
            },
            { scenePath, sites: visible },
          ),
        )
        .toEqual({
          count: 1,
          type: "base-elevation",
          ready: true,
          samples: visible.map(({ lon }) => ({
            z: ridge || +lon < -116.71875 ? 600 : -294,
            aligned: true,
            connected: true,
          })),
        });
    const checkOverview = async () => {
      await expect(pins).toHaveCount(6);
      await checkSurface();
      const clear = await page.locator(".overlay").evaluate((svg) => {
        const area = svg.getBoundingClientRect();
        const boxes = Array.from(svg.querySelectorAll(".badge"), (el) =>
          el.getBoundingClientRect(),
        );
        return (
          document.documentElement.scrollWidth === innerWidth &&
          boxes.every(
            (a, i) =>
              a.left >= area.left &&
              a.right <= area.right &&
              a.top >= area.top + 50 &&
              a.bottom <= area.bottom - 82 &&
              boxes
                .slice(i + 1)
                .every(
                  (b) =>
                    a.right <= b.left ||
                    b.right <= a.left ||
                    a.bottom <= b.top ||
                    b.bottom <= a.top,
                ),
          )
        );
      });
      expect(clear).toBe(true);
    };
    await checkOverview();
    const banning = sites.filter((site) => site.name === "Banning");
    const banningHaze = page.locator(`#haze-${banning[0].aqs}`);
    await expect(button("Banning, 21.8")).toBeVisible();
    await expect(banningHaze).toHaveCount(1);
    await expect(haze).toHaveCount(6);
    await page.locator(".atlas").screenshot({
      path: `../.cache/public-review/${width}-synthetic-scene.png`,
    });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
    if (ridge) {
      // Recreate the old viewing angle. The foreground ridge must hide the
      // entire symbol during free navigation, even though it is in frame.
      const blocked = await page.evaluate(
        async ({ path, site }) => {
          const { default: SceneView } = await import(path);
          const view = SceneView.views.at(0);
          await view.goTo(
            { target: view.center, tilt: 52, scale: view.scale },
            { animate: false },
          );
          const point = view.center.clone();
          point.longitude = +site.lon;
          point.latitude = +site.lat;
          const anchor = view.groundView.elevationSampler.queryElevation(point);
          const screen = view.toScreen(anchor);
          const hit = view.toMap(screen);
          return (
            screen.x > 0 &&
            screen.x < view.width &&
            screen.y > 0 &&
            screen.y < view.height &&
            hit?.z > anchor.z
          );
        },
        { path: scenePath, site: banning[0] },
      );
      expect(blocked).toBe(true);
      await expect(button("Banning, 21.8")).toHaveCount(0);
      await expect(pins).toHaveCount(5);
      await expect(banningHaze).toHaveCount(0);
      await expect(page.locator(".overlay line")).toHaveCount(5);
      await page.keyboard.press("Escape");
      await page.locator(".rank").filter({ hasText: "Banning" }).click();
    } else {
      await button("Banning, 21.8").press("Enter");
    }
    await expect(page.locator(".detail")).toContainText("Banning · 21.8 µg/m³");
    await expect(page.locator(".detail")).toContainText("58 days of data");
    await expect(pins).not.toHaveCount(6);
    await checkSurface(banning);
    await button("Reset extent").click();
    await checkOverview();
    await expect(button("Banning, 21.8")).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await page.getByLabel("Measurement").selectOption("peak");
    await expect(button("Banning, 100")).toBeVisible();
    await checkOverview();
    await page.getByLabel("Measurement").selectOption("mean");
    await checkOverview();
    const dots = () =>
      pins.evaluateAll((groups) =>
        groups.map((g) => {
          const dot = g.querySelector("circle[fill]:not([fill=none])")!;
          return [dot.getAttribute("cx"), dot.getAttribute("cy")];
        }),
      );
    const before = await dots();
    await button("Station haze").click();
    await expect(haze).toHaveCount(0);
    expect(await dots()).toEqual(before);
    await page.evaluate(
      async ({ path, ridge }) => {
        const { default: SceneView } = await import(path);
        const view = SceneView.views.at(0);
        const target = view.center.clone();
        target.x += 1000;
        await view.goTo(
          {
            target,
            heading: 8,
            tilt: ridge ? 34 : 47,
            scale: view.scale * 1.03,
          },
          { animate: false },
        );
      },
      { path: scenePath, ridge },
    );
    await expect.poll(dots).not.toEqual(before);
    await checkSurface();
    await page
      .getByRole("button", { name: /^Mira Loma,/ })
      .locator(".badge")
      .click();
    await expect(page.locator(".rank[aria-pressed=true]")).toContainText(
      "Mira Loma",
    );
    await expect(pins).not.toHaveCount(6);
    await checkSurface(sites.filter((site) => site.name === "Mira Loma"));
    await button("Reset north").click();
    await button("Reset extent").click();
    await expect(pins).toHaveCount(6);
    await checkOverview();
    await button("Expand map").click();
    await expect(button("Close expanded map")).toBeVisible();
    await checkOverview();
    await page.setViewportSize(
      width === 375
        ? { width: 414, height: 896 }
        : { width: ridge ? 1440 : 1920, height: 950 },
    );
    await checkOverview();
    await button("Reset extent").click();
    await checkOverview();
    await page.setViewportSize(viewport);
    if (ridge) {
      await button("PM2.5").click();
      await checkOverview();
      await expect(button("Banning, unreported")).toBeVisible();
      await button("PM10").click();
    }
    await page.keyboard.press("Escape");
    await expect(button("Expand map")).toBeFocused();
    await checkOverview();
    await button("PM2.5").click();
    await expect(button("PM2.5")).toHaveAttribute("aria-pressed", "true");
    await checkOverview();
    const unreported = button("Banning, unreported");
    await expect(unreported).toContainText("Unreported");
    await page.getByLabel("Measurement").selectOption("peak");
    await expect(page.getByLabel("Measurement")).toHaveValue("peak");
    await button("Station haze").click();
    await expect(haze).toHaveCount(3);
    await checkOverview();
    await expect(unreported.locator("circle").first()).toHaveAttribute(
      "fill",
      "white",
    );
    await expect(banningHaze).toHaveCount(0);
    await unreported.press("Enter");
    await expect(page.locator(".detail")).toContainText("Banning · Unreported");
    await expect(page.locator(".detail")).not.toContainText("Rank");
    await expect(pins).not.toHaveCount(6);
    await checkSurface(banning);
    await expect(banningHaze).toHaveCount(0);
    await button("Reset extent").click();
    await checkOverview();
    await expect(unreported).toHaveAttribute("aria-pressed", "true");
    await page.locator(".missing").filter({ hasText: "Mecca" }).click();
    await expect(page.locator(".detail")).toContainText("Mecca · Unreported");
    await expect(pins).not.toHaveCount(6);
    await checkSurface(sites.filter((site) => site.name === "Mecca"));
    await expect(
      page.getByRole("button", { name: "Mecca, unreported" }),
    ).toBeVisible();
    await expect(
      page.locator(`#haze-${sites.find((s) => s.name === "Mecca")!.aqs}`),
    ).toHaveCount(0);
    expect(runtime).toBe(1);
    await page
      .locator(".arcHost canvas")
      .first()
      .dispatchEvent("webglcontextlost");
    await expect(page.getByRole("alert")).toContainText("local locator");
    await expect(page.locator(".arcHost")).toHaveCount(0);
    await expect(note).toHaveCount(0);
    await expect(page.locator(".detail")).toContainText("Mecca · Unreported");
    await expect(button("Retry 3D")).toBeVisible();
    await expect(page.locator(".windFlow")).toHaveCount(0);
    expect(windRequests).toBe(1);
    if (width === 375) {
      denied = true;
      const previous = tiles;
      await button("Retry 3D").click();
      await expect(page.getByRole("alert")).toContainText("3D", {
        timeout: 15000,
      });
      expect(tiles).toBeGreaterThan(previous);
      expect(runtime).toBe(2);
      expect(windRequests).toBe(1);
      await expect(pins).toHaveCount(6);
      await expect(page.locator(".detail")).toContainText("Mecca · Unreported");
      denied = false;
      await button("Retry 3D").click();
      await expect(button("Reset north")).toBeVisible({ timeout: 30000 });
      await checkSurface();
      await expect(note).toBeVisible();
      await expect(page.locator(".windNote")).toContainText("Wind unavailable");
      await expect(toggle).toHaveAttribute("aria-pressed", "false");
      await expect(page.locator(".windFlow")).toHaveCount(0);
      await expect(haze).toHaveCount(3);
      await expect(page.locator(".detail")).toContainText("Mecca · Unreported");
      expect(windRequests).toBe(2);
      await toggle.press("Enter");
      await expect(page.locator(".windBase").first()).toBeVisible();
      expect(windRequests).toBe(3);
      expect(runtime).toBe(3);
      await toggle.click();
      await button("View in 2D").press("Enter");
      await expect(page.locator(".arcTools")).toBeVisible({ timeout: 15000 });
      await expect(button("Reset north")).toHaveCount(0);
      await expect(page.locator(".windFlow")).toHaveCount(0);
      await expect(toggle).toHaveCount(0);
      await button("View in 3D").press("Enter");
      await expect(button("Reset north")).toBeVisible({ timeout: 30000 });
      await checkSurface();
      await expect(toggle).toHaveAttribute("aria-pressed", "false");
      expect(windRequests).toBe(3);
      expect(runtime).toBe(5);
      await page.locator('nav a[href^="/method"]').click();
      await expect(page.locator(".arcHost")).toHaveCount(0);
      await expect
        .poll(() =>
          page.evaluate(async (path) => {
            const { default: SceneView } = await import(path);
            return SceneView.views.length;
          }, scenePath),
        )
        .toBe(0);
    }
  });
}
