import { test, expect, air, sample, inventory, common } from "./fixtures";
import AxeBuilder from "@axe-core/playwright";
import { readFile } from "node:fs/promises";

test("all five routes with independent disabled states and history", async ({
  page,
}) => {
  await page.goto("/method");
  await expect(page.getByText(/Road dust preview is disabled/)).toBeVisible();
  for (const path of ["/", "/road-dust", "/method", "/checks", "/sources"]) {
    await page.locator('nav a[href="' + path + '"]').click();
    await expect(page.locator("main")).toBeFocused();
    await page.reload();
    await expect(page.locator("nav [aria-current]")).toHaveAttribute(
      "href",
      path,
    );
    await expect(page.locator("h1")).toBeVisible();
  }
  await expect(page.getByText(/Downloads require/)).toBeVisible();
  await expect(page.getByText("Download CSV")).toHaveCount(0);
  await page.goBack();
  await expect(page).toHaveURL(/checks$/);
  await page.goForward();
  await expect(page).toHaveURL(/sources$/);
  await page.goto("/unknown");
  await page.getByText("Return to Overview").click();
  await expect(page.getByText(/Monitoring preview is disabled/)).toBeVisible();
});

test("linked map, tie, reported zero, keyboard, missing sites and keyless recovery", async ({
  page,
}) => {
  let sdk = false;
  page.on("request", (r) => {
    if (
      /runtime\.json|arc-assets|assets\/(arc-|SceneView-|terrain-|ceii-wind-)/.test(
        r.url(),
      )
    )
      sdk = true;
  });
  await page.route("**/monitoring/status", (r) => r.fulfill({ json: air }));
  await page.route("**/monitoring/stations", (r) => {
    expect(r.request().headers()["monitoring-version"]).toBe(air.version);
    return r.fulfill({ json: sample });
  });
  await page.goto("/");
  await expect(page.locator("h1")).toContainText("Test 5");
  await page.locator(".rank").last().click();
  await expect(page.locator(".detail")).toContainText("Test 0 · 0 µg/m³");
  await expect(page.locator("[data-pin][aria-pressed=true]")).toContainText(
    "Test 0",
  );
  await page.getByRole("button", { name: "Test 4, 4" }).press("Space");
  await expect(page.locator(".rank[aria-pressed=true]")).toContainText(
    "Test 4",
  );
  await page.locator("select").selectOption("peak");
  await expect(page.locator(".rank").first()).toContainText("Test 0");
  await page.getByRole("button", { name: "PM2.5" }).click();
  await expect(page.locator(".detail")).toContainText("Selected Test 0");
  await expect(page.locator(".rank")).toHaveCount(3);
  await expect(page.locator("h1")).toContainText("tied");
  await page.locator(".missing").first().click();
  await expect(page.locator(".detail")).toContainText("Unreported");
  await page.getByText("Full county").click();
  await page.getByLabel("Zoom in").click();
  await page.getByText("Reset extent").click();
  expect(sdk).toBe(false);
  await expect(page.getByRole("button", { name: "View in 3D" })).toHaveCSS(
    "animation-name",
    "none",
  );
  await page.getByText("Explore in ArcGIS", { exact: false }).click();
  await expect(page.getByRole("alert")).toContainText("local locator");
  expect(sdk).toBe(false);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.setViewportSize({ width: 320, height: 700 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    320,
  );
  await page.reload();
  await expect(page.locator("select")).toHaveValue("peak");
  await expect(page.locator(".rank")).toHaveCount(3);
});

test("conflicts restart once and recover explicitly", async ({ page }) => {
  let count = 0;
  await page.route("**/monitoring/status", (r) => {
    count++;
    return r.fulfill({ json: air });
  });
  await page.route("**/monitoring/stations", (r) =>
    count === 1
      ? r.fulfill({ status: 409, json: { error: "version_conflict" } })
      : r.fulfill({
          json: {
            ...sample,
            version: count === 2 ? "f".repeat(64) : air.version,
          },
        }),
  );
  await page.goto("/");
  await expect(page.getByText(/selected version changed/)).toBeVisible();
  expect(count).toBe(2);
  await expect(page.locator(".rank")).toHaveCount(0);
  await page
    .getByText(/selected version changed/)
    .getByText("Retry data")
    .click();
  await expect(page.locator(".rank")).toHaveCount(6);
});

test("local attachment selection and rejection", async ({ page }) => {
  await page.route("**/inventory/status", (r) =>
    r.fulfill({ json: inventory }),
  );
  await page.route("**/inventory/sources", (r) =>
    r.fulfill({
      json: {
        ...common,
        county: "Riverside",
        activity_unit: "million VMT/year",
        engine: "prd-1",
        contract: "riverside-1",
        policy: "decimal50-even-1",
        limitations: ["Fiction"],
        agency: "Test",
        title: "Fictional source",
        canonical: "https://ww2.arb.ca.gov/",
        locator: "Sample",
        rights: "Test only",
        rows: ["method", "pilot", "context"].map((role) => ({
          role,
          artifact: "Fake",
          parent: null,
          sha256: "f".repeat(64),
          version: "Artificial",
        })),
      },
    }),
  );
  let reject = false;
  await page.route("**/exports/inventory.*", (r) => {
    const u = new URL(r.request().url());
    expect(r.request().headers()["inventory-version"]).toBe(inventory.version);
    expect(Object.fromEntries(u.searchParams)).toEqual({
      road: "Major",
      pollutant: "PM10",
      path: "published_factor",
    });
    const item = {
      ...common,
      source: "CARB Section 7.9 Tables 10–11",
      grain: "road",
      road: "Major",
      pollutant: "PM10",
      path: "published_factor",
      scenario: "baseline",
      calculated: "1",
      basis: "published cells",
      reference: "2",
      signed: "-1",
      absolute: "1",
      relative_pct: "-50",
      zero_reference: false,
      result: "DISCREPANCY",
    };
    const csv = u.pathname.endsWith("csv");
    if (reject)
      return r.fulfill({
        status: 503,
        json: { error: "database_unavailable" },
      });
    return r.fulfill({
      contentType: csv ? "text/csv" : "application/json",
      headers: {
        "Access-Control-Expose-Headers": "Content-Disposition",
        "Content-Disposition":
          'attachment; filename="ceii-roads.' + (csv ? "csv" : "json") + '"',
      },
      body: csv
        ? Object.keys(item).join(",") +
          "\r\n" +
          Object.values(item).join(",") +
          "\r\n"
        : JSON.stringify([item]),
    });
  });
  await page.goto("/sources");
  await page.getByText(/Download road comparisons/).click();
  await page.getByLabel("Road class").selectOption("Major");
  for (const ext of ["JSON", "CSV"]) {
    const [dl] = await Promise.all([
      page.waitForEvent("download", { timeout: 5000 }),
      page.getByText("Download " + ext).click(),
    ]);
    expect(dl.suggestedFilename()).toBe("ceii-roads." + ext.toLowerCase());
    const raw = await readFile(await dl.path(), "utf8");
    expect(raw).toContain("Major");
    expect(raw).toContain("-50");
  }
  reject = true;
  page.on("download", () => {
    throw new Error("Saved a failed response");
  });
  await page.getByText("Download JSON").click();
  await expect(page.getByText(/No file saved/)).toBeVisible();
  await page.getByLabel("Road class").selectOption("Local");
  await expect(page.getByText(/No file saved/)).toHaveCount(0);
});

// Isolate the real deferred module from the normal keyless page. No basemap,
// external requests or privileged test mode in the application.
test("installed ArcGIS layer and failed initialization", async ({ page }) => {
  const { readdir } = await import("node:fs/promises");
  const assets = await readdir("../apps/web/dist/assets");
  const bundle = (ext: string) =>
    "/assets/" + assets.find((x) => x.startsWith("arc-") && x.endsWith(ext));
  await page.goto("/");
  await page.addStyleTag({ url: bundle(".css") });
  const result = await page.evaluate(
    async ({ url, sites }) => {
      const { mount } = await import(url);
      const container = document.createElement("div");
      container.style.cssText = "width:700px;height:440px;position:relative";
      document.body.append(container);
      const points = sites.map((site) => ({
        site,
        token: site.pm10.mean,
        color: "#365432",
      }));
      const first = new AbortController();
      first.abort();
      const rejected = await mount(
        container,
        points,
        () => {},
        first.signal,
        () => {},
      ).then(
        () => false,
        () => true,
      );
      const next = new AbortController();
      let failed = false;
      const session = await mount(
        container,
        points,
        () => {},
        next.signal,
        () => {
          failed = true;
        },
      );
      session.update(points, sites[0].aqs);
      session.zoom(1);
      session.reset();
      const canvas = container.querySelector("canvas");
      canvas?.dispatchEvent(new Event("webglcontextlost"));
      next.abort();
      return {
        rejected,
        failed,
        rendered: !!canvas,
        removed: !container.querySelector("canvas"),
      };
    },
    { url: bundle(".js"), sites: sample.sites },
  );
  expect(result).toEqual({
    rejected: true,
    failed: true,
    rendered: true,
    removed: true,
  });
});
