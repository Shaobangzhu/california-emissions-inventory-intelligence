import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Dust, Method } from "./Inventory";
import { paths, roadNames } from "./contracts";
import { scenarios } from "./data";

// Deliberately artificial equal road margins for exercising wire contracts.
const id = {
  mode: "local_preview",
  publication_authorized: false,
  dataset: "a".repeat(64),
  run: "b".repeat(64),
  version: "a".repeat(64) + "." + "b".repeat(64),
};
const meta = {
  ...id,
  geoid: "06065",
  county: "Riverside",
  year: 2023,
  category: "Uncontrolled primary entrained paved road dust",
  unit: "US short tons/year",
  activity_unit: "million VMT/year",
  edition: "September 2026",
  engine: "prd-1",
  contract: "riverside-1",
  policy: "decimal50-even-1",
  computation: "VERIFIED",
  scientific_status: "Artificial",
  limitations: ["Test only"],
};
const county = [...paths, null, null].map((path, i) => ({
  basin: null,
  district: null,
  road: null,
  grain: "county",
  basis: path ?? (i === 2 ? "published cells" : "printed totals"),
  path,
  scenario: path ? "baseline" : null,
  pollutant: "PM10",
  annual_vmt_million: "400",
  pm10_lb_per_million_vmt: i === 3 ? null : "200",
  mass: "40",
  county_mass: "40",
  contribution_pct: "100",
  activity_pct: "100",
  ranking: 1,
  difference_points: "0",
}));
const roads = county
  .slice(0, 3)
  .flatMap((a) =>
    roadNames.map((road) => ({
      ...a,
      road,
      grain: "road",
      annual_vmt_million: "100",
      mass: "10",
      contribution_pct: "25",
      activity_pct: "25",
    })),
  );
const variants = [
  ...Object.keys(scenarios).flatMap((f) => [f + "_minus", f + "_plus"]),
  ...Array.from({ length: 11 }, (_, i) => "other_" + i),
].map((scenario) => {
  const plus = scenario.endsWith("plus");
  const wet = scenario.startsWith("S04");
  const increase = plus !== wet;
  return {
    grain: "county",
    path: "engineering_equation",
    scenario,
    pollutant: "PM10",
    title: "Fictional " + scenario,
    parameter: wet ? "wet days" : "input",
    parameter_unit: wet ? "days/year" : "units",
    original: "100",
    modified: plus ? "110" : "90",
    interpretation: "Example",
    baseline: "baseline",
    reference: "40",
    mass: increase ? "44" : "36",
    applicable: true,
    unit: meta.unit,
    signed: increase ? "4" : "-4",
    absolute: "4",
    relative_pct: increase ? "10" : "-10",
    zero_reference: false,
    result: "RESPONSE",
  };
});
const method = {
  ...meta,
  allocation: "Test",
  published_factor: "Table 5",
  engineering_equation: "Equation",
  conversion: "Test",
  references: "Test",
  sensitivity: "Test",
  regional_limit: "Test",
  external_example: "Test",
};
const data: Record<string, unknown> = {
  status: id,
  metadata: meta,
  summary: { ...meta, rows: county },
  roads: { ...meta, rows: roads },
  methodology: method,
  sensitivity: { ...meta, rows: variants },
};
beforeEach(() => {
  vi.stubEnv("VITE_API_BASE_URL", "http://127.0.0.1:8000");
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: string, init: RequestInit) => {
      const u = new URL(input);
      const name = u.pathname.split("/").at(-1)!;
      if (name !== "status")
        expect(new Headers(init.headers).get("Inventory-Version")).toBe(
          id.version,
        );
      if (name === "sensitivity")
        expect(Object.fromEntries(u.searchParams)).toEqual({
          pollutant: "PM10",
          path: "engineering_equation",
        });
      return Response.json(data[name]);
    }),
  );
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});
it("uses reported shares, shared axes and server ranks", async () => {
  render(
    <MemoryRouter>
      <Dust />
    </MemoryRouter>,
  );
  await screen.findByText("25% of travel, 25% of estimated dust.");
  await userEvent.click(screen.getByRole("button", { name: /Major/ }));
  await screen.findByText("Major · Rank #1");
  expect(
    Array.from(document.querySelectorAll(".road .track span")).map((x) =>
      x.getAttribute("style")?.includes("41.66"),
    ),
  ).toEqual(Array(8).fill(true));
});
it("keeps PM10 fixed and pairs wet-day variants with the equation", async () => {
  render(
    <MemoryRouter initialEntries={["/method?pm=fine"]}>
      <Method />
    </MemoryRouter>,
  );
  const select = await screen.findByRole("combobox");
  await userEvent.selectOptions(select, "S04");
  await screen.findByText("-10.00%");
  expect(
    document.querySelector(".experiment:last-child")?.textContent,
  ).toContain("36.00");
  await userEvent.click(screen.getByText("10 fewer"));
  await screen.findByText("+10.00%");
  expect(
    document.querySelector(".experiment:last-child")?.textContent,
  ).toContain("44.00");
});
