import { useLocation } from "react-router";
import { useState, useEffect, useRef } from "react";
import { Conflict, download, message, type Reader } from "./api";
import { paths, roadNames, type Site } from "./contracts";
import { airLoad, nameOf, sourceLoad, useData } from "./data";
import { Pending, pm, Switch, Table, Title, useSize } from "./ui";

function Downloads({
  reader,
  fail,
}: {
  reader: Reader;
  fail: (e: unknown) => void;
}) {
  const size = useSize();
  const [path, setPath] = useState<string>(paths[0]);
  const [road, setRoad] = useState("");
  const [note, setNote] = useState("");
  const active = useRef<AbortController | null>(null);
  useEffect(() => {
    setNote("");
    return () => active.current?.abort();
  }, [size, road, path]);
  async function save(format: "csv" | "json") {
    active.current?.abort();
    const controller = (active.current = new AbortController());
    setNote("Preparing download…");
    try {
      await download(
        reader,
        format,
        { pollutant: size, path, ...(road ? { road } : {}) },
        controller.signal,
      );
      setNote(
        "Download requested for " +
          size +
          " · " +
          nameOf(path) +
          " · " +
          (road || "All roads") +
          ".",
      );
    } catch (e) {
      if (controller.signal.aborted || reader.signal.aborted) return;
      if (e instanceof Conflict) fail(e);
      else setNote(message(e) + " No file saved.");
    }
  }
  return (
    <details>
      <summary>Download road comparisons for local review</summary>
      <p>
        Selected {pm(size)} baseline against CARB displayed road cells. US short
        tons/year by road class. Keep GEOID as text. Private review only.
        Publication is unauthorized.
      </p>
      <div className="controls">
        <Switch />
        <select
          aria-label="Calculation path"
          value={path}
          onChange={(e) => setPath(e.target.value)}
        >
          {paths.map((p) => (
            <option key={p} value={p}>
              {nameOf(p)}
            </option>
          ))}
        </select>
        <select
          aria-label="Road class"
          value={road}
          onChange={(e) => setRoad(e.target.value)}
        >
          <option value="">All roads</option>
          {roadNames.map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
        <button className="primary" onClick={() => save("csv")}>
          Download CSV
        </button>
        <button className="primary" onClick={() => save("json")}>
          Download JSON
        </button>
      </div>
      <p aria-live="polite">{note}</p>
    </details>
  );
}
function siteURL(s: Site) {
  return s.record.endsWith(".html")
    ? "https://ww3.arb.ca.gov/carbapps/qaweb/iframe_site2.php?s_arb_code=" +
        s.record.slice(0, 5)
    : "https://www.aqmd.gov/docs/default-source/clean-air-plans/air-quality-monitoring-network-plan/aaqmnp-" +
        s.record +
        "#page=3";
}
export function Sources() {
  const air = useData("monitoring", airLoad);
  const dust = useData("inventory", sourceLoad);
  const a = air.data?.value,
    d = dust.data?.value;
  const { state } = useLocation();
  const selected = a?.sites.find((s) => s.aqs === state?.site);
  return (
    <>
      <Title topic="Sources" head="What was measured, and what was modeled?">
        The map and inventory answer different questions. Each has its own unit,
        coverage and source.
      </Title>
      <div className="story">
        <section className="pad sheet">
          <div className="eyebrow">
            Measured · <span className="units">µg/m³</span>
          </div>
          <h2>Particles in outdoor air</h2>
          {a ? (
            <p>
              South Coast AQMD reports PM₁₀ at {a.sites.length} sites and PM₂.₅
              at {a.sites.filter((s) => s.pm25.state === "reported").length} in
              the Riverside section of its 2023 table. These historical readings
              include all sources.
            </p>
          ) : (
            <Pending {...air} />
          )}
          <p>
            <a href="https://www.aqmd.gov/docs/default-source/air-quality/historical-data-by-year/2023-air-quality-data-tables.pdf#page=2">
              Read the district table · page 2 ↗
            </a>
          </p>
          {selected && (
            <details open>
              <summary>Selected monitor · {selected.name}</summary>
              <p>
                <a href={siteURL(selected)}>AQS {selected.aqs} ↗</a> ·{" "}
                {selected.area} · {selected.lat}°, {selected.lon}° (
                {selected.datum})
              </p>
              <Table
                label="Selected station coverage"
                heads={["Size", "Annual µg/m³", "High day µg/m³", "Days"]}
                rows={[selected.pm10, selected.pm25].map((v, i) => [
                  i ? "PM₂.₅" : "PM₁₀",
                  ...(v.state === "reported"
                    ? [v.mean, v.peak, v.days]
                    : ["Unreported", "—", "—"]),
                ])}
              />
            </details>
          )}
          {a && (
            <>
              <details>
                <summary>Site records and sampling coverage</summary>
                <p>
                  {a.method} {a.qualifications} Salton Sea Air Basin rows carry
                  **. Temecula Valley and Coachella Valley 2 have neither
                  statistic in the table. A blank does not establish whether a
                  monitor operated.
                </p>
                <Table
                  label="All reporting stations"
                  heads={[
                    "Station",
                    "AQS",
                    "Area",
                    "Size",
                    "Annual µg/m³",
                    "High day µg/m³",
                    "Days",
                    "Latitude",
                    "Longitude",
                    "Datum",
                  ]}
                  rows={a.sites.flatMap((s) =>
                    [s.pm10, s.pm25].map((v, i) => [
                      <a href={siteURL(s)}>{s.name} ↗</a>,
                      s.aqs,
                      s.area,
                      i ? "PM₂.₅" : "PM₁₀",
                      ...(v.state === "reported"
                        ? [v.mean, v.peak, v.days]
                        : ["Unreported", "—", "—"]),
                      s.lat,
                      s.lon,
                      s.datum,
                    ]),
                  )}
                />
              </details>
              <details>
                <summary>Map sources and preview limits</summary>
                <p>
                  {a.geography}.{" "}
                  <a href="https://aqs.epa.gov/aqsweb/airdata/download_files.html">
                    EPA annual monitor and site records
                  </a>{" "}
                  establish identity and coordinates.{" "}
                  <a href="https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.2023.html">
                    Census county geography
                  </a>{" "}
                  supplies orientation only. The locator uses a local
                  equirectangular projection. Datum differences are negligible
                  at this scale.
                </p>
                <p>
                  {a.rights} No exposure, compliance, health risk or road
                  attribution can be inferred.
                </p>
                <p>
                  Monitoring version {a.version} · Source registry {a.registry}{" "}
                  · County archive {a.county_sha256}
                </p>
              </details>
            </>
          )}
        </section>
        <aside className="tone">
          <div className="eyebrow">Modeled · US short tons/year</div>
          <h2>Dust lifted from roads</h2>
          <p>
            CEII uses travel, road classes and emission factors to estimate
            annual uncontrolled primary dust. This model cannot assign a share
            of any monitor reading to a road.
          </p>
          {d ? (
            <>
              <p>
                <a href={d.canonical + "#page=5"}>
                  {d.agency} · {d.title} ↗
                </a>
              </p>
              <p>
                {d.edition} · Tables 2–8 supply inputs and Tables 10–11 provide
                reference amounts. {d.rights}
              </p>
            </>
          ) : (
            <Pending {...dust} />
          )}
          <a href="https://www.epa.gov/sites/default/files/2020-10/documents/13.2.1_paved_roads.pdf#page=4">
            EPA AP-42 · January 2011 rain correction ↗
          </a>
        </aside>
      </div>
      {d && dust.data ? (
        <>
          {d.mode === "private_demo" ? (
            <p>
              Downloads are disabled for this private research demo.
              Redistribution has not been authorized.
            </p>
          ) : (
            <Downloads reader={dust.data.reader} fail={dust.fail} />
          )}
          <details>
            <summary>Inventory version, method and limitations</summary>
            <p>
              Dataset {d.dataset} · Run {d.run} · {d.engine} · {d.policy} ·{" "}
              {d.contract}
            </p>
            <p>
              {d.scientific_status}. {d.limitations.join(". ")}. {d.locator}
            </p>
            {d.rows.map((x) => (
              <p key={x.role}>
                {x.role} · {x.version} · SHA-256 {x.sha256}
              </p>
            ))}
          </details>
        </>
      ) : (
        <p>
          Downloads require a verified local inventory.{" "}
          {dust.error || "Checking availability…"}
        </p>
      )}
    </>
  );
}
