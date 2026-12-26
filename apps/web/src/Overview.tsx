import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Bridge } from "./Inventory";
import { airLoad, useData } from "./data";
import { Bar, fmt, Go, Pending, pm, Switch, Title, useSize } from "./ui";
import { loadWind, type Wind } from "./wind";
import { MapPanel, type Surface } from "./MapPanel";
import { rank, palette, type MarkerSite } from "./ranking";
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
export function Monitoring({
  data,
}: {
  data: Pick<Air, "boundary" | "method" | "qualifications"> & {
    sites: MarkerSite[];
  };
}) {
  const size = useSize();
  const [params, setParams] = useSearchParams();
  const metric = params.get("metric") === "peak" ? "peak" : "mean";
  const { points, reported, lo, hi } = rank(data.sites, size, metric);
  const alternate = rank(data.sites, size, metric === "peak" ? "mean" : "peak");
  const first = reported[0]!;
  const [choice, choose] = useState(first.site.aqs);
  const [surface, show] = useState<Surface>("locator");
  const previous2D = useRef<"locator" | "map">("locator");
  const [failed, setFailed] = useState<Surface>();
  const [wind, setWind] = useState<Wind | "loading" | "failed">();
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  function stopWind() {
    request.current?.abort();
    setWind(undefined);
  }
  function toggleWind() {
    if (wind && wind !== "failed") return stopWind();
    const controller = new AbortController();
    request.current = controller;
    setWind("loading");
    void loadWind(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setWind(data);
      })
      .catch(() => {
        if (!controller.signal.aborted) setWind("failed");
      });
  }
  const [haze, setHaze] = useState(true);
  const [expanded, expand] = useState(false);
  const expandButton = useRef<HTMLButtonElement>(null);
  const [focus, setFocus] = useState<{ id: string }>();
  function selectStation(id: string) {
    choose(id);
    if (surface === "scene") setFocus({ id });
  }
  function open(next: Surface) {
    if (surface !== "scene") previous2D.current = surface;
    setFailed(undefined);
    stopWind();
    show(next);
  }
  useEffect(() => {
    if (!expanded) return;
    function close(event: KeyboardEvent) {
      if (event.key === "Escape") {
        expand(false);
        expandButton.current?.focus({ preventScroll: true });
      }
    }
    window.addEventListener("keydown", close, true);
    return () => window.removeEventListener("keydown", close, true);
  }, [expanded]);
  const selected = points.find((x) => x.site.aqs === choice)!;
  const previousSize = size === "PM10" ? "PM2.5" : "PM10";
  const [lastSize, setLastSize] = useState(size);
  const [announcement, announce] = useState("");
  if (lastSize !== size) {
    setLastSize(size);
    if (selected.token === null) {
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
  return (
    <>
      <Title topic="Air monitoring" head={title}>
        Across {reported.length} sites in this table,{" "}
        {peak ? "daily peaks" : "annual averages"}{" "}
        {hi === lo
          ? "were " + first.token
          : "ranged from " + fmt(lo, digits) + " to " + fmt(hi, digits)}{" "}
        µg/m³.{" "}
        {peak ? "Peak dates can differ." : "Readings include all sources."}
      </Title>
      <div
        className={"sheet monitoring" + (expanded ? " expanded" : "")}
        onBlur={(event) => {
          if (
            expanded &&
            event.relatedTarget &&
            !event.currentTarget.contains(event.relatedTarget)
          )
            expandButton.current?.focus({ preventScroll: true });
        }}
      >
        <div className="toolbar between">
          <div className="controls">
            <Switch />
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
          </div>
          <div className="controls mapOptions">
            <button
              className="hazeToggle"
              aria-pressed={haze}
              onClick={() => setHaze(!haze)}
            >
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path d="M3 8h10a3 3 0 1 0-3-3M2 12h17a3 3 0 1 0-3-3M5 16h9a3 3 0 1 1-3 3" />
              </svg>
              Station haze
              <span aria-hidden="true" />
            </button>
            {surface === "scene" && (
              <button
                className="hazeToggle windToggle"
                aria-pressed={!!wind && wind !== "failed"}
                onClick={toggleWind}
              >
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path d="M3 7h7M2 12h20m-5-5 5 5-5 5M5 17h6" />
                </svg>
                Santa Ana Winds
                <span aria-hidden="true" />
              </button>
            )}
            <ModeSwitch
              scene={surface === "scene"}
              change={(scene) => open(scene ? "scene" : previous2D.current)}
            />
          </div>
        </div>
        <div className="geo">
          <section className="atlas" aria-label="Station map">
            <div className="mapActions">
              <button
                className="link"
                onClick={() =>
                  open(surface !== "locator" ? "locator" : (failed ?? "map"))
                }
              >
                {surface !== "locator"
                  ? "Return to locator"
                  : failed
                    ? "Retry ArcGIS"
                    : "Explore in ArcGIS ↗"}
              </button>
              <button
                ref={expandButton}
                aria-label={expanded ? "Close expanded map" : "Expand map"}
                aria-expanded={expanded}
                onClick={() => expand(!expanded)}
              >
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path
                    d={
                      expanded
                        ? "M5 5l14 14M19 5 5 19"
                        : "M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6"
                    }
                  />
                </svg>
              </button>
            </div>
            <MapPanel
              points={points}
              selected={choice}
              choose={selectStation}
              focus={focus}
              boundary={data.boundary}
              surface={surface}
              haze={haze}
              wind={typeof wind === "object" ? wind : undefined}
              fail={() => {
                stopWind();
                show("locator");
                setFailed(surface);
              }}
            />
            <div className="legend between">
              <span>
                {fmt(lo, digits)}{" "}
                {hi === lo ? (
                  <i style={{ background: first.color }} />
                ) : (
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
              {wind && (
                <span className="windNote" role="status">
                  {typeof wind === "string" ? (
                    <>
                      {wind === "loading"
                        ? "Loading historical wind…"
                        : "Wind unavailable. Select Santa Ana Winds to retry."}
                      <br />
                      {haze && "Haze compares station readings. "}No pollutant
                      dispersion is modeled.
                    </>
                  ) : (
                    <>
                      <strong>Santa Ana Winds · Oct 30, 2023, 8 AM PDT</strong>
                      {" · "}
                      <a
                        href="https://rapidrefresh.noaa.gov/hrrr/"
                        target="_blank"
                        rel="noreferrer"
                      >
                        NOAA HRRR
                      </a>{" "}
                      historical analysis · 10 m above ground · 3 km grid ·{" "}
                      <a
                        href="https://www.weather.gov/media/sgx/documents/weatherhistory.pdf#page=175"
                        target="_blank"
                        rel="noreferrer"
                      >
                        NWS event
                      </a>
                      <br />
                      Arrows point downwind. Pulses compare modeled wind speeds
                      without a travel time scale. 2023 PM summaries do not
                      describe this hour.
                      {haze && " Haze tilt is illustrative."} No pollutant
                      dispersion is modeled.
                    </>
                  )}
                </span>
              )}
              {!wind && (
                <span className="hazeNote">
                  Haze compares station readings. No pollution spread is
                  modeled.
                </span>
              )}
              {surface === "scene" && (
                <span>
                  Terrain vertically exaggerated 6× for visualization.
                </span>
              )}
            </div>
            {failed && (
              <p className="notice" role="alert">
                ArcGIS {failed === "scene" ? "3D" : "2D"} is unavailable. The
                local locator remains available.{" "}
                {failed === "scene" && (
                  <button className="link" onClick={() => open("map")}>
                    Explore in ArcGIS ↗
                  </button>
                )}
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
                  onClick={() => selectStation(x.site.aqs)}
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
                      onClick={() => selectStation(x.site.aqs)}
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

// Remember discovery across route changes within this document only.
let discovery: "new" | "seen" | "used" = "new";

function ModeSwitch({
  scene,
  change,
}: {
  scene: boolean;
  change: (scene: boolean) => void;
}) {
  const button = useRef<HTMLButtonElement>(null);
  const [cue, setCue] = useState<typeof discovery | "pulse">(discovery);
  useEffect(() => {
    if (cue !== "new" || !window.IntersectionObserver) return;
    let active = true;
    const observer = new IntersectionObserver(
      (entries) => {
        if (
          !active ||
          discovery !== "new" ||
          !entries.some((e) => e.intersectionRatio >= 0.85)
        )
          return;
        observer.disconnect();
        discovery = "seen";
        if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches)
          setCue("pulse");
        else setCue("seen");
      },
      { threshold: 0.85 },
    );
    observer.observe(button.current!);
    return () => {
      active = false;
      observer.disconnect();
    };
  }, [cue]);
  return (
    <div className="tabs dimensions" role="group" aria-label="Map dimension">
      <button aria-pressed={!scene} onClick={() => scene && change(false)}>
        2D
      </button>
      <button
        ref={button}
        className={
          cue === "used" ? "" : cue === "pulse" ? "gold pulse" : "gold"
        }
        aria-pressed={scene}
        onAnimationEnd={(e) => {
          if (e.animationName === "goldenPulse" && discovery === "seen")
            setCue("seen");
        }}
        onClick={() => {
          discovery = "used";
          setCue("used");
          if (!scene) change(true);
        }}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
          <path d="m2 19 7-14 5 9 3-5 5 10ZM6 11l3 1 2-3" />
        </svg>
        3D
      </button>
    </div>
  );
}
