import { useState, useEffect, useMemo, type ReactNode } from "react";
import { useLocation } from "react-router";
import { Monitoring } from "./Overview";
import { RoadBridge, RoadChart, MethodStory, CheckChart } from "./Inventory";
import { region, scenarios } from "./data";
import { fmt, Pending, pm, signed, Table, Title, useSize } from "./ui";
import { snapshot, roadView, type Snapshot } from "./snapshot";

const monitoringNotes = {
  method:
    "The annual arithmetic mean and maximum 24-hour mean summarize available days. Coverage varies by site.",
  qualifications:
    "Peak dates can differ. A blank means the table reports no statistic. It does not establish whether a monitor operated.",
};

function PublicSources({ data }: { data: Snapshot }) {
  const { state } = useLocation();
  const selected = data.monitoring.sites.find((s) => s.aqs === state?.site);
  return (
    <>
      <Title topic="Sources" head="What was measured, and what was modeled?">
        Monitors sample outdoor air from many sources. The road dust calculation
        estimates mass released over a year.
      </Title>
      <div className="story">
        <section className="sheet pad">
          <div className="eyebrow">
            Measured · <span className="units">µg/m³</span>
          </div>
          <h2>Particles in outdoor air</h2>
          <p>
            <a href="https://www.aqmd.gov/docs/default-source/air-quality/historical-data-by-year/2023-air-quality-data-tables.pdf#page=2">
              South Coast AQMD · Air Quality 2023, p. 2 ↗
            </a>
          </p>
          {selected && (
            <p>
              Selected monitor · {selected.name} · AQS {selected.aqs} · PM₁₀
              coverage {selected.pm10.days} days · PM₂.₅{" "}
              {selected.pm25.state === "reported"
                ? selected.pm25.days + " days"
                : "unreported"}
            </p>
          )}
          <p>
            {monitoringNotes.method} {monitoringNotes.qualifications}
          </p>
          <p>
            Note g combines reference and equivalent PM₁₀ methods and excludes
            certain high-wind readings at or above 155 µg/m³.
          </p>
          <p>
            Note i describes PM₂.₅ reference measurements, gap filling with
            equivalent or special-purpose measurements in Metropolitan
            Riverside, and exclusions for fireworks.
          </p>
          <details>
            <summary>Locations and map credits</summary>
            <p>
              <a href="https://aqs.epa.gov/aqsweb/airdata/download_files.html">
                EPA AirData ↗
              </a>{" "}
              supplies site locations from the 2023 annual monitor file and June
              2026 site directory. Points are rounded to 0.01°.
            </p>
            <p>
              The simplified{" "}
              <a href="https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.2023.html">
                US Census Bureau TIGER/Line 2023 ↗
              </a>{" "}
              outline shows Riverside County (06065) for orientation. Esri
              supplies Topographic Base and World Elevation in 3D and Light Gray
              in 2D.
            </p>
          </details>
        </section>
        <aside className="tone">
          <div className="eyebrow">Modeled · US short tons/year</div>
          <h2>Dust lifted from paved roads</h2>
          <p>
            <a href="https://ww2.arb.ca.gov/sites/default/files/2026-09/CARB%20Entrained%20Paved%20Road%20Dust%20Methodology%202026_0.pdf#page=5">
              CARB · September 2026 · Section 7.9 ↗
            </a>
          </p>
          <p>
            Tables 2–3 (pp. 7, 10–11) give annual travel and allocation shares.
            The road mix comes from 2022. Table 5 (pp. 14–15) gives adjusted
            PM₁₀ factors. Table 8 (p. 20) supplies the fine fraction. Tables
            10–11 (pp. 23–26) provide printed regional totals for comparison.
          </p>
          <p>
            The sensitivity analysis uses the equation on p. 5, Tables 4, 6 and
            7 (pp. 13, 16, 18), and the rain adjustment in{" "}
            <a href="https://www.epa.gov/sites/default/files/2020-10/documents/13.2.1_paved_roads.pdf#page=4">
              US EPA AP-42 §13.2.1 · January 2011, pp. 4–5 ↗
            </a>
            .
          </p>
        </aside>
      </div>
      <p className="context">
        Independent portfolio project. No agency affiliation or endorsement.
        These results do not establish compliance, exposure or the source of
        particles at a monitor.
      </p>
    </>
  );
}

function PublicChecks({ data }: { data: Snapshot }) {
  const size = useSize();
  const rows = data.estimates[size].checks;
  const county = rows[2]!;
  return (
    <>
      <CheckChart
        rows={rows}
        summary={
          <p className="sub">
            County {pm(size)} · <b>{fmt(county.calculated, 6)}</b> estimated vs.{" "}
            <b>{fmt(county.reference)}</b> summed from CARB printed regional
            totals ({+county.signed > 0 ? "+" : ""}
            {fmt(county.signed, 6)} US short tons/year).
          </p>
        }
        details={
          <Table
            label="Selected comparisons"
            heads={[
              "Area",
              "CEII",
              "CARB printed",
              "Difference",
              "% of reference",
            ]}
            rows={rows.map((x) => [
              region(x),
              fmt(x.calculated, 6),
              fmt(x.reference),
              (+x.signed > 0 ? "+" : "") + fmt(x.signed, 6),
              signed(x.relative_pct, 4),
            ])}
          />
        }
      />
      <p className="context">
        Each difference subtracts the CARB reference from the CEII estimate. The
        percentage divides that difference by the same reference. The county
        uses all four regions. The chart highlights two. Estimates retain full
        precision until display.
      </p>
      <details>
        <summary>What remains unresolved?</summary>
        <p>
          Rounded travel shares, a Local silt proxy and countywide rainfall
          limit interpretation. The freeway silt value falls below the AP-42
          test range. A small county difference cannot validate a regional
          estimate or establish regulatory accuracy.
        </p>
        <p>
          In the separate El Dorado example (Table 13, p. 33), the Major road
          result and total remain unresolved under the tested rounding
          assumptions. Neither enters the Riverside calculation.
        </p>
      </details>
    </>
  );
}

function PublicMethod({ data }: { data: Snapshot }) {
  const { local } = roadView(data, "PM10");
  return (
    <MethodStory
      local={local}
      method={{
        allocation:
          "CEII allocates county travel by road class and region using Tables 2–3",
        engineering_equation:
          "The adjusted factor is 10⁶ × k × silt^0.91 × weight^1.02 × (1 − wet days / (4 × 365)), where k is the PM₁₀ multiplier in lb per vehicle-mile",
        conversion:
          "CEII multiplies modeled PM₁₀ by the ratio of PM₂.₅ to PM₁₀ fractions in CARB Profile 471.",
      }}
      rows={data.engineering_pm10.map((x) => ({
        ...x,
        title: Object.entries(scenarios).find(([key]) =>
          x.scenario.startsWith(key + "_"),
        )![1],
        interpretation: "Hypothetical county response to one input change",
      }))}
    />
  );
}

export function Public({
  render,
}: {
  render: (pages: ReactNode[]) => ReactNode;
}) {
  const [data, set] = useState<Snapshot>();
  const [error, fail] = useState("");
  const [attempt, retry] = useState(0);
  const size = useSize();
  const roads = useMemo(() => data && roadView(data, size), [data, size]);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      const res = await fetch("/snapshot.json", {
        mode: "same-origin",
        redirect: "error",
        credentials: "omit",
        cache: "no-store",
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]),
      });
      if (
        res.status !== 200 ||
        res.headers.get("content-type")?.split(";")[0] !== "application/json"
      )
        throw new Error();
      const value = snapshot.parse(await res.json());
      if (!controller.signal.aborted) set(value);
    }
    void load().catch(() => {
      if (!controller.signal.aborted)
        fail("The Riverside snapshot is missing or invalid.");
    });
    return () => controller.abort();
  }, [attempt]);
  if (!data || !roads)
    return (
      <Pending
        error={error}
        retry={() => {
          fail("");
          retry((n) => n + 1);
        }}
      />
    );
  return render([
    <>
      <Monitoring autoScene data={{ ...data.monitoring, ...monitoringNotes }} />
      <RoadBridge local={roads.local} />
    </>,
    <RoadChart value={roads} key={size} />,
    <PublicMethod data={data} />,
    <PublicChecks data={data} />,
    <PublicSources data={data} />,
  ]);
}
