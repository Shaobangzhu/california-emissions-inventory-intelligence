import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Bridge } from "./Inventory";
import { airLoad, useData } from "./data";
import { Bar, fmt, Go, Pending, pm, Switch, Title, useSize } from "./ui";
import { MapPanel } from "./MapPanel";
import { rank, palette } from "./ranking";
import type { Air } from "./contracts";

export function Overview() {
  const air = useData("monitoring", airLoad);
  const size = useSize();
  return (
    <>
      {air.data ? (
        <Monitoring data={air.data.value} />
      ) : (
        <>
          <Title topic="Air monitoring" head="Particles in outdoor air">
            Historical site readings · Annual averages and highest days in
            micrograms per cubic meter.
          </Title>
          <Pending {...air} />
        </>
      )}
      <Bridge key={size} />
    </>
  );
}
function Monitoring({ data }: { data: Air }) {
  const size = useSize();
  const [params, setParams] = useSearchParams();
  const metric = params.get("metric") === "peak" ? "peak" : "mean";
  const { points, reported, lo, hi } = rank(data.sites, size, metric);
  const alternate = rank(data.sites, size, metric === "peak" ? "mean" : "peak");
  const first = reported[0]!;
  const [choice, choose] = useState(first.site.aqs);
  const [explore, setExplore] = useState(false);
  const [failed, setFailed] = useState(false);
  const selected = points.find((x) => x.site.aqs === choice)!;
  const previousSize = size === "PM10" ? "PM2.5" : "PM10";
  const [lastSize, setLastSize] = useState(size);
  const [announcement, announce] = useState("");
  if (lastSize !== size) {
    setLastSize(size);
    if (!selected.token) {
      choose(first.site.aqs);
      announce(
        "No " +
          pm(size) +
          " reading at " +
          selected.site.name +
          ". Selected " +
          first.site.name +
          ".",
      );
    } else
      announce("Switched from " + pm(previousSize) + " to " + pm(size) + ".");
  }
  const missing = points.filter((x) => x.token === null);
  const other = (id: string) =>
    alternate.points.find((x) => x.site.aqs === id)!.rank;
  const leaders = reported.filter((x) => x.rank === 1);
  const peak = metric === "peak";
  const movement = reported
    .map((x) => ({
      name: x.site.name,
      year: peak ? other(x.site.aqs)! : x.rank!,
      high: peak ? x.rank! : other(x.site.aqs)!,
    }))
    .sort((a, b) => b.year - b.high - (a.year - a.high))[0]!;
  const digits = peak ? (size === "PM10" ? 0 : 1) : size === "PM10" ? 1 : 2;
  const title =
    leaders.length === 1
      ? first.site.name +
        " had the highest " +
        (peak ? "one-day " : "annual ") +
        pm(size) +
        (peak ? " reading." : " average.")
      : "Several sites tied for the highest " +
        pm(size) +
        (peak ? " day." : " average.");
  const period = peak ? "Highest 24-hour average" : "Annual average";
  const key = import.meta.env.VITE_ARCGIS_API_KEY?.trim();
  const available = !!key && !key.startsWith("YOUR_");
  return (
    <>
      <Title topic="Air monitoring" head={title}>
        Across {reported.length} sites in this table,{" "}
        {peak ? "daily peaks" : "annual averages"}{" "}
        {hi === lo
          ? "were " + hi
          : "ranged from " + fmt(lo, digits) + " to " + fmt(hi, digits)}{" "}
        µg/m³.{" "}
        {peak ? "Peak dates can differ." : "Readings include all sources."}
      </Title>
      <div className="sheet">
        <div className="toolbar between">
          <Switch />
          <div className="controls">
            <select
              aria-label="Measurement"
              value={metric}
              onChange={(e) => {
                if (e.target.value === "peak") params.set("metric", "peak");
                else params.delete("metric");
                setParams(params, { replace: true });
              }}
            >
              <option value="mean">Annual average</option>
              <option value="peak">Highest day</option>
            </select>
            <button
              className="link"
              onClick={() => {
                setFailed(false);
                setExplore(!explore);
              }}
            >
              {explore
                ? "Return to locator"
                : failed
                  ? "Retry ArcGIS"
                  : "Explore in ArcGIS ↗"}
            </button>
          </div>
        </div>
        <div className="geo">
          <section className="atlas" aria-label="Station map">
            <MapPanel
              points={points}
              selected={choice}
              choose={choose}
              boundary={data.boundary}
              explore={explore && available}
              fail={() => {
                setExplore(false);
                setFailed(true);
              }}
            />
            <div className="legend between">
              <span>
                {fmt(lo, digits)}{" "}
                {hi !== lo && (
                  <>
                    <i
                      style={{
                        background:
                          "linear-gradient(90deg," + palette.join(",") + ")",
                      }}
                    />
                    {fmt(hi, digits)}
                  </>
                )}{" "}
                µg/m³
              </span>
              <span>
                Relative to {reported.length} sites{" "}
                {missing.length > 0 && " · ○ Unreported"}
              </span>
              <span>South Coast AQMD</span>
            </div>
            {(failed || (explore && !available)) && (
              <p className="notice" role="alert">
                {failed
                  ? "ArcGIS unavailable."
                  : "No development key configured."}{" "}
                The local locator remains available.
              </p>
            )}
          </section>
          <div className="side">
            <div className="ranking">
              <h2>How do the sites compare?</h2>
              <p className="sub">
                {period} ·{" "}
                <span aria-label="micrograms per cubic meter">µg/m³</span>
              </p>
              {reported.map((x) => (
                <button
                  className="rank"
                  key={x.site.aqs}
                  onClick={() => choose(x.site.aqs)}
                  aria-pressed={choice === x.site.aqs}
                >
                  <span className="between">
                    <span>{x.site.name}</span>
                    <b>{x.token}</b>
                  </span>
                  <Bar v={Number(x.token)} max={hi} color={x.color} />
                </button>
              ))}
              {missing.length > 0 && (
                <div className="sub">
                  Unreported here ·{" "}
                  {missing.map((x) => (
                    <button
                      className="missing"
                      key={x.site.aqs}
                      onClick={() => choose(x.site.aqs)}
                      aria-pressed={choice === x.site.aqs}
                    >
                      {x.site.name}
                    </button>
                  ))}
                </div>
              )}
            </div>
            <div className="detail" aria-live="polite">
              <span className="sr">{announcement}</span>
              <div className="between">
                <b>
                  {selected.site.name} ·{" "}
                  {selected.token === null
                    ? "Unreported"
                    : selected.token + " µg/m³"}
                </b>
                <Link
                  to={"/sources" + (size === "PM2.5" ? "?pm=fine" : "")}
                  state={{ site: choice }}
                >
                  Site info ↗
                </Link>
              </div>
              {selected.reading.state === "reported" ? (
                <p>
                  {period} · {selected.reading.days} days of data. Rank #
                  {selected.rank} of {reported.length}.
                </p>
              ) : (
                <p>No {pm(size)} value in this table.</p>
              )}
            </div>
          </div>
        </div>
      </div>
      <div className="between context">
        <p>
          Colors compare sites. Sampling ranges from{" "}
          {Math.min(
            ...reported.map((p) =>
              p.reading.state === "reported" ? p.reading.days : 365,
            ),
          )}{" "}
          to{" "}
          {Math.max(
            ...reported.map((p) =>
              p.reading.state === "reported" ? p.reading.days : 0,
            ),
          )}{" "}
          days. No values are inferred between stations.
        </p>
        <Go to="/checks">Check the evidence</Go>
      </div>
      {movement.year !== movement.high && (
        <p className="sub">
          {movement.name} ranked #{movement.year} by annual average and #
          {movement.high} by highest day among these sites.
        </p>
      )}
      <details className="explain">
        <summary>What do the numbers mean?</summary>
        <p>
          PM₁₀ includes particles up to about 10 micrometers across. PM₂.₅ is
          the finer portion. {data.method} {data.qualifications}
        </p>
        <p>
          Historical readings cannot establish current air quality, neighborhood
          exposure, compliance, comparative health risk or attribution. The
          symbols rescale with each selection. Bars start at zero. Equal values
          share rank.
        </p>
      </details>
    </>
  );
}
