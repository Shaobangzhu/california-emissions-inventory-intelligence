import { z } from "zod";

const hash = z.string().regex(/^[a-f0-9]{64}$/);
const decimal = z
  .string()
  .regex(/^-?\d+(?:\.\d+)?(?:E[+-]?\d+)?$/i)
  .refine((x) => Number.isFinite(Number(x)));
const positive = decimal.refine((x) => Number(x) >= 0);
const text = z.string().min(1).max(1024);
const mode = {
  mode: z.enum(["local_preview", "private_demo"]),
  publication_authorized: z.literal(false),
};
export const disabled = z.strictObject({
  ...mode,
  mode: z.literal("disabled"),
});
export const airId = z.strictObject({ ...mode, version: hash });
const identity = { ...mode, dataset: hash, run: hash, version: z.string() };
export const dustId = z.strictObject(identity);
const scope = { geoid: z.literal("06065"), year: z.literal(2023) };
const massUnit = z.literal("US short tons/year");
const shared = {
  ...identity,
  ...scope,
  unit: massUnit,
  category: z.literal("Uncontrolled primary entrained paved road dust"),
  edition: z.literal("September 2026"),
  computation: z.literal("VERIFIED"),
  scientific_status: text,
};
const meta = {
  ...shared,
  county: z.literal("Riverside"),
  activity_unit: z.literal("million VMT/year"),
  engine: z.literal("prd-1"),
  contract: z.literal("riverside-1"),
  policy: z.literal("decimal50-even-1"),
  limitations: z.array(text),
};
export const metadata = z.strictObject(meta);
export const paths = ["published_factor", "engineering_equation"] as const;
export const roadNames = ["Local", "Major", "Collector", "Freeway"] as const;
const path = z.enum(paths);
const road = z.enum(roadNames);
const pollutant = z.enum(["PM10", "PM2.5"]);
export type Size = z.infer<typeof pollutant>;
const result = z.enum([
  "VERIFIED",
  "DISCREPANCY",
  "CONSISTENT_WITH_ROUNDING",
  "LIMITATION",
  "UNRESOLVED",
  "ZERO_REFERENCE",
  "RESPONSE",
]);
const place = {
  basin: z.enum(["MD", "SC", "SS"]).nullable(),
  district: z.enum(["MOJ", "SC"]).nullable(),
  road: road.nullable(),
};
const dims = {
  ...place,
  pollutant,
  grain: z.enum(["county", "region", "road", "cell"]),
  path: path.nullable(),
  scenario: z.literal("baseline").nullable(),
};
const aggregate = z.strictObject({
  ...dims,
  basis: z.enum([...paths, "published cells", "printed totals"]),
  annual_vmt_million: positive,
  pm10_lb_per_million_vmt: positive.nullable(),
  mass: positive,
  county_mass: positive,
  contribution_pct: positive.nullable(),
  activity_pct: positive,
  ranking: z.int().positive(),
  difference_points: decimal.nullable(),
});
export type Aggregate = z.infer<typeof aggregate>;
const delta = {
  unit: massUnit,
  signed: decimal,
  absolute: positive,
  relative_pct: decimal.nullable(),
  zero_reference: z.boolean(),
  result,
};
const comparison = z.strictObject({
  ...dims,
  ...delta,
  value_basis: z.enum([...paths, "published cells"]),
  basis: z.enum(["published cells", "printed totals", "published_factor"]),
  calculated: positive,
  reference: positive,
});
export type Comparison = z.infer<typeof comparison>;
const factor = z.strictObject({
  ...place,
  ...delta,
  unit: z.literal("lb PM10/million VMT"),
  grain: z.literal("cell"),
  path: z.literal("engineering_equation"),
  scenario: z.literal("baseline"),
  published: positive,
  equation: positive,
});
const response = z.strictObject({
  ...delta,
  grain: z.literal("county"),
  path,
  scenario: text,
  pollutant,
  title: text,
  parameter: text,
  parameter_unit: text,
  original: decimal,
  modified: decimal,
  interpretation: text,
  baseline: z.literal("baseline"),
  reference: positive,
  mass: positive,
  applicable: z.literal(true),
});
const finding = z.strictObject({
  code: text,
  scope: text,
  category: text,
  severity: z.enum(["info", "warning"]),
  result,
  detail: text,
  evidence: decimal.nullable(),
  unit: text,
  source: text,
  follow_up: text.nullable(),
});
export const methodology = z.strictObject({
  ...meta,
  allocation: text,
  published_factor: text,
  engineering_equation: text,
  conversion: text,
  references: text,
  sensitivity: text,
  regional_limit: text,
  external_example: text,
});
export const sources = z.strictObject({
  ...meta,
  agency: text,
  title: text,
  canonical: z
    .url()
    .refine(
      (x) =>
        new URL(x).origin === "https://ww2.arb.ca.gov" &&
        !new URL(x).username &&
        !new URL(x).password,
    ),
  locator: text,
  rights: text,
  rows: z
    .array(
      z.strictObject({
        role: z.enum(["method", "pilot", "context"]),
        artifact: text,
        parent: text.nullable(),
        sha256: hash,
        version: text,
      }),
    )
    .length(3)
    .refine((rows) => new Set(rows.map((s) => s.role)).size === 3),
});
const report = <T extends z.ZodType>(row: T, count: number) =>
  z.strictObject({ ...meta, rows: z.array(row).length(count) });
export const summary = report(aggregate, 4),
  roads = report(aggregate, 12),
  regions = report(aggregate, 16),
  cells = report(aggregate, 32),
  factors = report(factor, 16),
  quality = report(finding, 30),
  sensitivity = report(response, 19);
export const comparisons = (count: number) => report(comparison, count);
export const exported = z.strictObject({
  ...shared,
  mode: z.literal("local_preview"),
  source: z.literal("CARB Section 7.9 Tables 10–11"),
  grain: z.literal("road"),
  road,
  pollutant,
  path,
  scenario: z.literal("baseline"),
  ...delta,
  calculated: positive,
  basis: z.literal("published cells"),
  reference: positive,
});
const concentration = z.string().regex(/^\d{1,4}(\.\d{1,2})?$/);
const reading = z
  .strictObject({
    state: z.literal("reported"),
    days: z.int().min(1).max(365),
    mean: concentration,
    peak: concentration,
  })
  .refine((x) => +x.mean <= +x.peak);
const station = z.strictObject({
  aqs: z.string().regex(/^06065\d{4}$/),
  name: text.max(60),
  area: text.max(80),
  record: z.string().regex(/^(\d{5}\.html|[a-z-]+\.pdf)$/),
  lat: decimal.refine((x) => +x > 33 && +x < 35),
  lon: decimal.refine((x) => +x > -118 && +x < -114),
  datum: z.enum(["NAD83", "WGS84"]),
  pm10: reading,
  pm25: z.union([reading, z.strictObject({ state: z.literal("unreported") })]),
});
export const stations = z
  .strictObject({
    ...mode,
    ...scope,
    version: hash,
    registry: hash,
    county_sha256: hash,
    unit: z.literal("µg/m³"),
    source: text,
    method: text,
    qualifications: text,
    rights: text,
    geography: text,
    boundary: z
      .array(
        z.tuple([z.number().min(-118).max(-114), z.number().min(33).max(35)]),
      )
      .min(4)
      .max(512),
    sites: z.array(station).length(6),
  })
  .refine(
    ({ sites, boundary }) =>
      new Set(sites.map((s) => s.aqs)).size === sites.length &&
      new Set(sites.map((s) => s.name)).size === sites.length &&
      sites.filter((s) => s.pm25.state === "reported").length === 3 &&
      String(boundary[0]) === String(boundary.at(-1)),
  );
export type Air = z.infer<typeof stations>;
export type Site = z.infer<typeof station>;
