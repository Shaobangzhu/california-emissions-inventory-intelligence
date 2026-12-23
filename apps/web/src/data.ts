import { useEffect, useState } from "react";
import { Reader, Conflict, select, message, ensure, type Kind } from "./api";
import * as c from "./contracts";

type Generation<T> = { value: T; reader: Reader };
export function useData<T>(kind: Kind, load: (reader: Reader) => Promise<T>) {
  const [data, setData] = useState<Generation<T>>();
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState({ generation: 0, restarted: false });
  function retry(restarted = false) {
    setData(undefined);
    setError("");
    setAttempt((n) => ({ generation: n.generation + 1, restarted }));
  }
  function fail(e: unknown) {
    if (e instanceof Conflict && !attempt.restarted) retry(true);
    else {
      setData(undefined);
      setError(message(e));
    }
  }
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    async function read() {
      await Promise.resolve();
      signal.throwIfAborted();
      const id = await select(kind, signal);
      signal.throwIfAborted();
      if (!id) {
        setError(
          (kind === "inventory" ? "Road dust" : "Monitoring") +
            " preview is disabled. Open the verified local preview to see these data.",
        );
        return;
      }
      const reader = new Reader(kind, id, signal);
      const value = await load(reader);
      if (!signal.aborted) setData({ reader, value });
    }
    void read().catch((e) => {
      if (!signal.aborted) fail(e);
    });
    return () => controller.abort();
  }, [attempt, kind, load]);
  return { data, error, retry: () => retry(), fail };
}

export const airLoad = (r: Reader) => r.get("stations", c.stations);
export const sourceLoad = (r: Reader) => r.get("sources", c.sources);
export const nameOf = (b: string) =>
  ({
    published_factor: "CEII · Table 5 factors",
    engineering_equation: "CEII · Engineering equation",
    "published cells": "CARB · Displayed road cells",
    "printed totals": "CARB · Printed regional totals",
  })[b] ?? b;
export const region = (r: { basin: string | null; district: string | null }) =>
  r.basin ? r.basin + " / " + r.district : "County";
const pairs = ["MD / MOJ", "MD / SC", "SC / SC", "SS / SC"];
function checkRows(
  rows: c.Aggregate[],
  grain: c.Aggregate["grain"],
  size: c.Size,
) {
  const seen = new Set<string>();
  for (const a of rows) {
    const key = [a.basis, a.road, region(a)].join("|");
    ensure(
      !seen.has(key) &&
        a.pollutant === size &&
        a.grain === grain &&
        (a.path
          ? a.basis === a.path && a.scenario === "baseline"
          : !a.scenario &&
            (a.basis === "published cells" || a.basis === "printed totals")) &&
        (["cell", "road"].includes(grain)
          ? !!a.road && a.basis !== "printed totals"
          : a.road === null) &&
        (["cell", "region"].includes(grain)
          ? pairs.includes(region(a))
          : !a.basin && !a.district) &&
        (grain !== "cell" || a.path) &&
        (a.contribution_pct === null) === (Number(a.county_mass) === 0) &&
        (a.difference_points === null) === (a.contribution_pct === null),
    );
    seen.add(key);
  }
  return rows;
}
async function county(r: Reader, pollutant: c.Size) {
  return checkRows(
    (await r.get("summary", c.summary, { pollutant })).rows,
    "county",
    pollutant,
  );
}
export async function roadLoad(r: Reader, pollutant: c.Size) {
  const meta = await r.get("metadata", c.metadata);
  const totals = await county(r, pollutant);
  const rows = checkRows(
    (await r.get("roads", c.roads, { pollutant })).rows,
    "road",
    pollutant,
  );
  for (const a of rows) {
    const total = totals.find((t) => t.basis === a.basis);
    ensure(total && +total.mass === +a.county_mass);
  }
  const published = rows.filter((a) => a.path === "published_factor");
  return {
    rows,
    meta,
    totals,
    published,
    local: published.find((a) => a.road === "Local")!,
    total: totals.find((a) => a.path === "published_factor")!,
  };
}
export type Roads = Awaited<ReturnType<typeof roadLoad>>;
async function differences(
  r: Reader,
  pollutant: c.Size,
  grain: c.Comparison["grain"],
  count: number,
) {
  const { rows } = await r.get("comparisons", c.comparisons(count), {
    grain,
    pollutant,
  });
  const keys = new Set<string>();
  for (const a of rows) {
    const key = [a.path, a.basis, region(a), a.road].join("|");
    ensure(
      !keys.has(key) &&
        a.grain === grain &&
        a.pollutant === pollutant &&
        a.value_basis === (a.path ?? "published cells") &&
        (a.path
          ? a.scenario === "baseline"
          : !a.scenario && a.basis === "printed totals") &&
        a.zero_reference === (+a.reference === 0) &&
        a.zero_reference === (a.relative_pct === null) &&
        (["region", "cell"].includes(grain)
          ? pairs.includes(region(a))
          : !a.basin && !a.district) &&
        (["road", "cell"].includes(grain)
          ? !!a.road && a.basis !== "printed totals"
          : !a.road) &&
        (a.basis !== "published_factor" || a.path === "engineering_equation"),
    );
    keys.add(key);
  }
  return rows;
}
export async function drill(r: Reader, pollutant: c.Size) {
  const regions = checkRows(
    (await r.get("regions", c.regions, { pollutant })).rows,
    "region",
    pollutant,
  );
  const cells = checkRows(
    (await r.get("cells", c.cells, { pollutant })).rows,
    "cell",
    pollutant,
  );
  const factors = (await r.get("factors", c.factors)).rows;
  ensure(
    new Set(factors.map((f) => region(f) + f.road)).size === 16 &&
      factors.every(
        (f) =>
          pairs.includes(region(f)) &&
          f.road &&
          f.zero_reference === (+f.published === 0),
      ),
  );
  const comparisons = [
    ...(await differences(r, pollutant, "road", 12)),
    ...(await differences(r, pollutant, "cell", 48)),
    ...(await differences(r, pollutant, "region", 24)),
  ];
  return { regions, cells, factors, comparisons };
}
export const scenarios = {
  S01: "Miles driven",
  S03_local: "Local road silt",
  S02: "Average vehicle weight",
  S04: "Wet days",
};
export async function methodLoad(r: Reader) {
  const { local, totals } = await roadLoad(r, "PM10");
  const method = await r.get("methodology", c.methodology);
  const { rows } = await r.get("sensitivity", c.sensitivity, {
    pollutant: "PM10",
    path: "engineering_equation",
  });
  const baseline = totals.find((t) => t.path === "engineering_equation")!;
  ensure(
    local.pm10_lb_per_million_vmt !== null &&
      rows.every(
        (x) =>
          x.path === baseline.path &&
          x.pollutant === "PM10" &&
          +x.reference === +baseline.mass,
      ) &&
      new Set(rows.map((x) => x.scenario)).size === rows.length,
  );
  for (const family of Object.keys(scenarios))
    for (const dir of ["plus", "minus"])
      ensure(rows.some((x) => x.scenario === family + "_" + dir));
  return { local, method, rows };
}
export async function checkLoad(r: Reader, pollutant: c.Size) {
  const totals = await county(r, pollutant);
  const countyRows = await differences(r, pollutant, "county", 6);
  const regional = await differences(r, pollutant, "region", 24);
  const findings = (await r.get("quality", c.quality)).rows;
  const method = await r.get("methodology", c.methodology);
  const rows = [...regional, ...countyRows]
    .filter(
      (a) => a.basis === "printed totals" && a.path === "published_factor",
    )
    .sort(
      (a, b) =>
        [...pairs, "County"].indexOf(region(a)) -
        [...pairs, "County"].indexOf(region(b)),
    );
  ensure(
    rows.length === 5 &&
      countyRows.every((row) => {
        const value = totals.find((x) => x.basis === row.value_basis);
        const ref = totals.find((x) => x.basis === row.basis);
        return (
          value &&
          ref &&
          +value.mass === +row.calculated &&
          +ref.mass === +row.reference
        );
      }),
  );
  return { totals, countyRows, regional, rows, findings, method };
}
