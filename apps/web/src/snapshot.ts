import { z } from "zod";
import type { Size } from "./contracts";

const decimal = z
  .string()
  .regex(/^-?\d{1,12}(\.\d{1,100})?(E-\d{1,2})?$/)
  .refine((x) => Number.isFinite(+x));
const amount = decimal.refine((x) => +x >= 0);
const positive = amount.refine((x) => +x > 0);
const concentration = z.string().regex(/^\d{1,4}(\.\d{1,2})?$/);
const reported = z
  .strictObject({
    state: z.literal("reported"),
    days: z.int().min(1).max(365),
    mean: concentration,
    peak: concentration,
  })
  .refine((x) => +x.mean <= +x.peak);
const site = z
  .strictObject({
    name: z.enum([
      "Rubidoux",
      "Mira Loma",
      "Lake Elsinore",
      "Banning",
      "Palm Springs",
      "Mecca",
    ]),
    aqs: z.string().regex(/^06065\d{4}$/),
    lat: z.string().regex(/^3[34]\.\d{2}$/),
    lon: z.string().regex(/^-11[4-7]\.\d{2}$/),
    pm10: reported,
    pm25: z.union([
      reported,
      z.strictObject({ state: z.literal("unreported") }),
    ]),
  })
  .refine(
    (s) =>
      (s.pm25.state === "unreported") ===
        ["Lake Elsinore", "Banning", "Mecca"].includes(s.name) &&
      (s.name !== "Banning" || s.pm10.days === 58),
  );
const monitoring = z
  .strictObject({
    unit: z.literal("µg/m³"),
    boundary: z
      .array(
        z.tuple([z.number().min(-118).max(-114), z.number().min(33).max(35)]),
      )
      .min(4)
      .max(512),
    sites: z.array(site).length(6),
  })
  .refine(
    ({ sites, boundary }) =>
      String(boundary[0]) === String(boundary.at(-1)) &&
      new Set(boundary.map(String)).size === boundary.length - 1 &&
      new Set(sites.map((s) => [s.lon, s.lat].join())).size === 6 &&
      new Set(sites.map((s) => s.aqs)).size === 6 &&
      new Set(sites.map((s) => s.name)).size === 6,
  );

const road = z.strictObject({
  road: z.enum(["Local", "Major", "Collector", "Freeway"]),
  ranking: z.int().min(1).max(4),
  mass: amount,
  annual_vmt_million: amount,
  activity_pct: amount,
  contribution_pct: amount,
  difference_points: decimal,
});
const delta = { reference: positive, signed: decimal, relative_pct: decimal };
const check = z.strictObject({
  basin: z.literal("MD").nullable(),
  district: z.enum(["MOJ", "SC"]).nullable(),
  calculated: amount,
  ...delta,
});
const close = (a: number, b: number) => Math.abs(a - b) < 1e-9;
const series = z
  .strictObject({
    annual_vmt_million: positive,
    roads: z.array(road).length(4),
    checks: z.array(check).length(3),
  })
  .refine(({ roads, checks, annual_vmt_million }) => {
    if (checks.length !== 3) return false;
    const total = +checks[2]!.calculated;
    return (
      new Set(roads.map((r) => r.road)).size === 4 &&
      checks[0]!.basin === "MD" &&
      checks[0]!.district === "MOJ" &&
      checks[1]!.basin === "MD" &&
      checks[1]!.district === "SC" &&
      checks[2]!.basin === null &&
      checks[2]!.district === null &&
      checks.every(
        (x) =>
          close(+x.calculated - +x.reference, +x.signed) &&
          close((100 * +x.signed) / +x.reference, +x.relative_pct),
      ) &&
      close(
        roads.reduce((n, r) => n + +r.mass, 0),
        total,
      ) &&
      close(
        roads.reduce((n, r) => n + +r.annual_vmt_million, 0),
        +annual_vmt_million,
      ) &&
      roads.every(
        (r) =>
          close(+r.contribution_pct, (100 * +r.mass) / total) &&
          close(
            +r.activity_pct,
            (100 * +r.annual_vmt_million) / +annual_vmt_million,
          ) &&
          close(+r.difference_points, +r.contribution_pct - +r.activity_pct) &&
          r.ranking === 1 + roads.filter((t) => +t.mass > +r.mass).length,
      )
    );
  });
const units = {
  S01: "million VMT/year",
  S02: "US tons/vehicle",
  S03_local: "g/m²",
  S04: "days/year",
};
const experiment = z
  .strictObject({
    scenario: z.string().regex(/^(S01|S02|S03_local|S04)_(minus|plus)$/),
    parameter_unit: z.string(),
    original: positive,
    modified: positive,
    mass: amount,
    ...delta,
  })
  .refine((x) => {
    const family = x.scenario.replace(
      /_(minus|plus)$/,
      "",
    ) as keyof typeof units;
    const wet = family === "S04";
    const sign = x.scenario.endsWith("_plus") ? 1 : -1;
    return (
      x.parameter_unit === units[family] &&
      close(+x.modified - +x.original, sign * (wet ? 10 : +x.original / 10)) &&
      sign * +x.signed * (wet ? -1 : 1) > 0 &&
      close(+x.mass - +x.reference, +x.signed) &&
      close((100 * +x.signed) / +x.reference, +x.relative_pct)
    );
  });
export const snapshot = z
  .strictObject({
    geoid: z.literal("06065"),
    year: z.literal(2023),
    unit: z.literal("US short tons/year"),
    activity_unit: z.literal("million VMT/year"),
    basis: z.literal("published_factor"),
    monitoring,
    estimates: z.strictObject({ PM10: series, "PM2.5": series }),
    local_pm10_lb_per_million_vmt: positive,
    engineering_pm10: z
      .array(experiment)
      .length(8)
      .refine(
        (rows) =>
          new Set(rows.map((x) => x.scenario)).size === 8 &&
          rows.every((x) => x.reference === rows[0]!.reference),
      ),
  })
  .refine((data) => {
    const { PM10, "PM2.5": fine } = data.estimates;
    const local = PM10.roads.find((r) => r.road === "Local");
    return (
      !!local &&
      // Check the Profile 471 ratio (0.0686 / 0.4572) for each road.
      PM10.roads.every((r) => {
        const f = fine.roads.find((x) => x.road === r.road);
        return (
          !!f &&
          +r.annual_vmt_million === +f.annual_vmt_million &&
          close(+f.mass, (+r.mass * 343) / 2286)
        );
      }) &&
      data.engineering_pm10.every(
        (x) =>
          !x.scenario.startsWith("S01_") ||
          +x.original === +PM10.annual_vmt_million,
      ) &&
      close(
        (+local.annual_vmt_million * +data.local_pm10_lb_per_million_vmt) /
          2000,
        +local.mass,
      )
    );
  });
export type Snapshot = z.infer<typeof snapshot>;

export function roadView(data: Snapshot, pollutant: Size) {
  const { roads, checks, annual_vmt_million } = data.estimates[pollutant];
  const published = roads.map((r) => ({
    ...r,
    pollutant,
    pm10_lb_per_million_vmt:
      r.road === "Local" ? data.local_pm10_lb_per_million_vmt : undefined,
  }));
  return {
    published,
    local: published.find((r) => r.road === "Local")!,
    total: { mass: checks[2]!.calculated, annual_vmt_million },
  };
}
