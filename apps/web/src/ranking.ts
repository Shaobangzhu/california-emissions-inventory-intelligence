import type { Site, Size } from "./contracts";
export type Metric = "mean" | "peak";
export const palette = ["#83c4b1", "#55a296", "#278782", "#096555", "#103e38"];
export type MarkerSite = Pick<
  Site,
  "name" | "aqs" | "lat" | "lon" | "pm10" | "pm25"
>;
export function rank(sites: MarkerSite[], size: Size, metric: Metric) {
  const records = sites.map((site) => {
    const reading = size === "PM10" ? site.pm10 : site.pm25;
    return {
      site,
      reading,
      token: reading.state === "reported" ? reading[metric] : null,
    };
  });
  const sorted = records
    .flatMap((x) => (x.token === null ? [] : [{ ...x, token: x.token }]))
    .sort(
      (a, b) => +b.token - +a.token || a.site.aqs.localeCompare(b.site.aqs),
    );
  const hi = Number(sorted[0]?.token),
    lo = Number(sorted.at(-1)?.token);
  function color(v: string | null) {
    return v === null
      ? "#657771"
      : palette[hi === lo ? 3 : Math.round((4 * (+v - lo)) / (hi - lo))]!;
  }
  const points = records.map((x) => ({
    ...x,
    color: color(x.token),
    rank:
      x.token === null
        ? null
        : 1 + sorted.filter((y) => +y.token > Number(x.token)).length,
  }));
  return {
    points,
    reported: sorted.map((x) => points.find((y) => y.site === x.site)!),
    hi,
    lo,
  };
}
export type Point = ReturnType<typeof rank>["points"][number];
