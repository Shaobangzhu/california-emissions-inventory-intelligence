import { test as base, expect } from "@playwright/test";

export const test = base.extend<{ guard: void }>({
  guard: [
    async ({ page }, use) => {
      const failures: string[] = [];
      page.on("pageerror", (e) => failures.push(e.name));
      await page.route("**/*", (route) => {
        const u = new URL(route.request().url());
        if (
          ["http://127.0.0.1:4173", "http://127.0.0.1:8000"].includes(u.origin)
        )
          return route.continue();
        failures.push(u.hostname);
        return route.abort();
      });
      await use();
      expect(failures).toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

export const air = {
  mode: "local_preview",
  publication_authorized: false,
  version: "a".repeat(64),
};
export const sample = {
  ...air,
  year: 2023,
  geoid: "06065",
  unit: "µg/m³",
  registry: "b".repeat(64),
  county_sha256: "c".repeat(64),
  source: "Fictional table",
  rights: "Synthetic only",
  method: "Fictional method",
  qualifications: "Synthetic only",
  geography: "Fictional locator",
  boundary: [
    [-117.8, 33.1],
    [-116, 33.1],
    [-116, 34.2],
    [-117.8, 33.1],
  ],
  sites: Array.from({ length: 6 }, (_, i) => ({
    aqs: "06065999" + i,
    name: "Test " + i,
    record: "00000.html",
    datum: "WGS84",
    area: "Fictional",
    lat: "33." + (2 + i),
    lon: "-116." + i,
    pm10: {
      state: "reported",
      days: 10 + i,
      mean: String(i),
      peak: String(15 - i),
    },
    pm25:
      i < 3
        ? { state: "reported", days: 5, mean: "1.00", peak: "4" }
        : { state: "unreported" },
  })),
};
export const inventory = {
  mode: "local_preview",
  publication_authorized: false,
  dataset: "d".repeat(64),
  run: "e".repeat(64),
  version: "d".repeat(64) + "." + "e".repeat(64),
};
export const common = {
  ...inventory,
  geoid: "06065",
  year: 2023,
  category: "Uncontrolled primary entrained paved road dust",
  edition: "September 2026",
  unit: "US short tons/year",
  computation: "VERIFIED",
  scientific_status: "Fictional only",
};
