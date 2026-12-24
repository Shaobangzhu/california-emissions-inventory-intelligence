import type { Site, Size } from "./contracts";
export type Metric = "mean" | "peak";
export const palette = ["#187b79", "#539e84", "#dfac33", "#e1743c", "#b9344b"];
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
  const points = records.map((x) => {
    if (x.token === null)
      return { ...x, color: "#657771", relative: null, rank: null };
    const value = Number(x.token);
    const relative = hi === lo ? 0.5 : (value - lo) / (hi - lo);
    return {
      ...x,
      relative,
      color: palette[Math.round(4 * relative)]!,
      rank: 1 + sorted.filter((y) => +y.token > value).length,
    };
  });
  return {
    points,
    reported: sorted.map((x) => points.find((y) => y.site === x.site)!),
    hi,
    lo,
  };
}
export type Point = ReturnType<typeof rank>["points"][number];
