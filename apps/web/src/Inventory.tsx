import { useCallback, useState, type ReactNode } from "react";
import { type Reader, message, Conflict } from "./api";
import type { Aggregate, Comparison } from "./contracts";
import {
  checkLoad,
  drill,
  methodLoad,
  nameOf,
  region,
  roadLoad,
  scenarios,
  useData,
} from "./data";
import { Bar, fmt, Go, Pending, pm, signed, Table, Title, useSize } from "./ui";

function Aggregates({ rows }: { rows: Aggregate[] }) {
  return (
    <Table
      label={rows[0]!.grain + " totals and shares"}
      heads={[
        "Basis",
        "Basin / district",
        "Road",
        "Million VMT/yr",
        "Tons/yr",
        "County tons/yr",
        "Travel %",
        "Mass %",
        "Rank",
        "Gap (pp)",
        "PM₁₀ lb/million VMT",
      ]}
      rows={rows.map((a) => [
        nameOf(a.basis),
        region(a),
        a.road,
        a.annual_vmt_million,
        a.mass,
        a.county_mass,
        fmt(a.activity_pct, 6),
        fmt(a.contribution_pct, 6),
        a.ranking,
        fmt(a.difference_points, 6),
        a.pm10_lb_per_million_vmt,
      ])}
    />
  );
}
function Differences({ rows, label }: { rows: Comparison[]; label: string }) {
  return (
    <Table
      label={label}
      heads={[
        "Basin / district",
        "Road",
        "Series",
        "Reference basis",
        "Value",
        "Reference",
        "Signed",
        "Absolute",
        "Relative",
        "Diagnostic",
      ]}
      rows={rows.map((a) => [
        region(a),
        a.road,
        nameOf(a.value_basis),
        nameOf(a.basis),
        a.calculated,
        a.reference,
        a.signed,
        a.absolute,
        signed(a.relative_pct, 6),
        a.result,
      ])}
    />
  );
}
function DrillDown({
  reader,
  fail,
}: {
  reader: Reader;
  fail: (e: unknown) => void;
}) {
  const size = useSize();
  const [result, set] = useState<Awaited<ReturnType<typeof drill>>>();
  const [error, setError] = useState("");
  const [started, start] = useState(false);
  function load() {
    start(true);
    setError("");
    void drill(reader, size)
      .then(set)
      .catch((e) => {
        if (!reader.signal.aborted) {
          if (e instanceof Conflict) fail(e);
          else setError(message(e));
        }
      });
  }
  return (
    <details
      onToggle={(e) => {
        if (e.currentTarget.open && !started) load();
      }}
    >
      <summary>View the four regional totals, road cells and factors</summary>
      <p>
        {pm(size)} · US short tons/year. Each basin and district pair is an
        accounting group. Shares and ranks use the entire county for each series
        and grain. VMT means vehicle-miles traveled. Gaps are percentage points.
      </p>
      {!result ? (
        <Pending error={error} retry={load} />
      ) : (
        <>
          <h3>Regional totals</h3>
          <Aggregates rows={result.regions} />
          <details>
            <summary>Roads within each region</summary>
            <Aggregates rows={result.cells} />
          </details>
          <details>
            <summary>Road, region and cell differences</summary>
            <p>
              Series minus reference. Percentages use that reference. CARB
              prints totals at regional level only.
            </p>
            <Differences
              label="Road, cell and regional comparisons"
              rows={result.comparisons}
            />
          </details>
          <details>
            <summary>PM₁₀ factors · pounds per million vehicle-miles</summary>
            <Table
              label="PM10 factors"
              heads={[
                "Basin / district",
                "Road",
                "Table 5",
                "Equation",
                "Equation minus Table 5",
                "Absolute",
                "Relative",
                "Diagnostic",
              ]}
              rows={result.factors.map((f) => [
                region(f),
                f.road,
                f.published,
                f.equation,
                f.signed,
                f.absolute,
                signed(f.relative_pct, 6),
                f.result,
              ])}
            />
          </details>
        </>
      )}
    </details>
  );
}
type Road = Pick<
  Aggregate,
  | "road"
  | "ranking"
  | "pollutant"
  | "activity_pct"
  | "contribution_pct"
  | "difference_points"
  | "mass"
  | "annual_vmt_million"
> & { pm10_lb_per_million_vmt?: string | null };
function Shares({ local }: { local: Road }) {
  return (
    <div>
      {[
        ["Miles traveled", local.activity_pct, "#b58c4b"],
        ["Dust · " + pm(local.pollutant), local.contribution_pct, "#0b7061"],
      ].map(([label, v, color]) => (
        <div className="mini" key={label}>
          {label}
          <Bar v={Number(v)} color={color!} />
          <b>{fmt(v!, 1)}%</b>
        </div>
      ))}
      <small>Local share of the county · CEII Table 5 estimate</small>
    </div>
  );
}
export function useRoads() {
  const size = useSize();
  return useData(
    "inventory",
    useCallback((r: Reader) => roadLoad(r, size), [size]),
  );
}
export function Bridge() {
  const state = useRoads();
  return (
    <RoadBridge
      local={state.data?.value.local}
      pending={<Pending {...state} />}
    />
  );
}
export function RoadBridge({
  local,
  pending,
}: {
  local?: Road;
  pending?: ReactNode;
}) {
  return (
    <div className="bridge">
      <section>
        <div className="eyebrow">A separate question · Modeled emissions</div>
        <h2>Which roads stir up the most dust?</h2>
        <p>
          {local && local.contribution_pct !== null && (
            <>
              Local roads carry {fmt(local.activity_pct, 0)}% of travel and
              account for about {fmt(local.contribution_pct, 0)}% of estimated
              paved road dust.{" "}
            </>
          )}
          This model estimates US short tons per year. It cannot tell us how
          much dust reached a monitor.
        </p>
        <Go to="/road-dust">Explore road dust</Go>
      </section>
      {local && local.contribution_pct !== null ? (
        <Shares local={local} />
      ) : local ? (
        <p>County mass is zero. Shares are undefined.</p>
      ) : (
        pending
      )}
    </div>
  );
}
export function RoadChart({
  value,
}: {
  value: {
    published: Road[];
    local: Road;
    total: Pick<Aggregate, "mass" | "annual_vmt_million">;
  };
}) {
  const { published, local, total } = value;
  const [selected, set] = useState(local);
  const size = pm(local.pollutant);
  const max = Math.max(
    60,
    ...published.flatMap((a) => [+a.activity_pct, Number(a.contribution_pct)]),
  );
  const zero = local.contribution_pct === null;
  return (
    <>
      <Title
        topic="Paved road dust"
        toggle
        head={
          zero
            ? "Local dust share is undefined."
            : fmt(local.activity_pct, 0) +
              "% of travel, " +
              fmt(
                local.contribution_pct,
                import.meta.env.MODE === "public" ? 1 : 0,
              ) +
              "% of estimated dust."
        }
      >
        {zero
          ? "The county mass is zero."
          : "The model assumes a higher silt loading on local roads. A higher dust factor means each mile contributes more estimated dust."}
      </Title>
      <div className="story">
        <section className="sheet pad">
          <h2>Travel and dust by road class</h2>
          <div className="keys">
            <span>Share of {size} dust</span>
            <span>Share of miles</span>
          </div>
          {published.map((a) => (
            <button
              className="road"
              key={a.road}
              aria-pressed={a === selected}
              onClick={() => set(a)}
            >
              <span className="between">
                <b>{a.road}</b>
                <small>{fmt(a.mass)} tons/yr</small>
              </span>
              <span className="barline">
                <span className="sr">Dust </span>
                {a.contribution_pct !== null && (
                  <Bar v={+a.contribution_pct} max={max} />
                )}
                <b>
                  {a.contribution_pct === null
                    ? "Undefined"
                    : fmt(a.contribution_pct, 1) + "%"}
                </b>
              </span>
              <span className="barline">
                <span className="sr">Travel </span>
                <Bar v={+a.activity_pct} max={max} color="#b58c4b" />
                <b>{fmt(a.activity_pct, 1)}%</b>
              </span>
            </button>
          ))}
          <small>
            Both scales run from 0 to {max}%. Select a road for its inputs.
          </small>
        </section>
        <aside>
          <div className="tone">
            <div className="eyebrow">County total · {size}</div>
            <div className="big">{fmt(total.mass)}</div>
            <b>US short tons of road dust per year</b>
            <p>
              CEII estimates uncontrolled primary entrained paved road dust
              using CARB Table 5 factors and{" "}
              {fmt(+total.annual_vmt_million / 1000, 1)} billion vehicle-miles
              of travel. Exhaust, tires and brakes are excluded.
            </p>
            <p>
              PM₂.₅ is included in PM₁₀. The same fine fraction applies to each
              road class.
            </p>
            <Go to="/method">Follow one calculation</Go>
          </div>
          <div className="pad" aria-live="polite">
            <h3>
              {selected.road} · Rank #{selected.ranking}
            </h3>
            <p>
              {fmt(selected.annual_vmt_million, 2)} million vehicle-miles/year
              {selected.pm10_lb_per_million_vmt !== undefined &&
                (selected.pm10_lb_per_million_vmt === null
                  ? " · No single factor"
                  : " · " +
                    fmt(selected.pm10_lb_per_million_vmt) +
                    " lb PM₁₀ per million miles")}
              .
            </p>
            <p>
              {fmt(selected.mass)} tons of {size} per year. Dust share minus
              travel share is{" "}
              {selected.difference_points === null
                ? "undefined"
                : fmt(selected.difference_points) + " percentage points"}
              .
            </p>
            <Go to="/checks">Compare the estimates</Go>
          </div>
        </aside>
      </div>
    </>
  );
}
export function Dust() {
  const state = useRoads();
  if (!state.data)
    return (
      <>
        <Title
          topic="Paved road dust"
          head="Travel and dust by road class"
          toggle
        >
          Modeled emissions · US short tons/year
        </Title>
        <Pending {...state} />
      </>
    );
  const { value, reader } = state.data;
  return (
    <>
      <RoadChart value={value} />
      <details>
        <summary>Compare both calculations and CARB road cells</summary>
        <p>
          {value.meta.category} · {pm(value.local.pollutant)} ·{" "}
          {value.meta.unit}. Each row uses its own county denominator. Gap is
          mass share minus travel share in percentage points.
        </p>
        <Aggregates rows={value.rows} />
      </details>
      <DrillDown reader={reader} fail={state.fail} />
    </>
  );
}
const methodTitle = (
  <Title topic="How it works" head="How do miles become tons of dust?">
    Start with local roads in 2023. This PM₁₀ example combines miles driven with
    the dust a vehicle is expected to lift on each mile.
  </Title>
);
export function Method() {
  const state = useData("inventory", methodLoad);
  if (!state.data)
    return (
      <>
        {methodTitle}
        <Pending {...state} />
      </>
    );
  return <MethodStory {...state.data.value} />;
}
type MethodData = Awaited<ReturnType<typeof methodLoad>>;
export function MethodStory({
  local,
  method,
  rows,
}: {
  local: Road;
  method: Pick<
    MethodData["method"],
    "allocation" | "engineering_equation" | "conversion"
  >;
  rows: Pick<
    MethodData["rows"][number],
    | "mass"
    | "reference"
    | "signed"
    | "relative_pct"
    | "scenario"
    | "title"
    | "original"
    | "modified"
    | "parameter_unit"
    | "interpretation"
  >[];
}) {
  const [family, set] = useState("S01");
  const [dir, choose] = useState("plus");
  const x = rows.find((a) => a.scenario === family + "_" + dir)!;
  const wet = family === "S04";
  return (
    <>
      {methodTitle}
      <section className="sheet pad formula">
        <div>
          <h2>Travel on local roads</h2>
          <div className="stat">{fmt(local.annual_vmt_million, 0)}</div>
          <small>
            million miles · {fmt(local.activity_pct, 0)}% of county travel
          </small>
        </div>
        <span>×</span>
        <div>
          <h2>Dust per million miles</h2>
          <div className="stat">
            {fmt(local.pm10_lb_per_million_vmt ?? null)}
          </div>
          <small>pounds of PM₁₀ · CARB Table 5</small>
        </div>
        <span>÷ 2,000 =</span>
        <div>
          <h2>Local road dust</h2>
          <div className="stat">{fmt(local.mass)}</div>
          <small>US short tons of PM₁₀ per year</small>
        </div>
      </section>
      <p className="sub">
        One US short ton is 2,000 pounds. Repeat for each road class, then sum
        the four results.
      </p>
      <div className="story block">
        <section className="sheet pad">
          <h2>Change one assumption</h2>
          <p>
            Try a precomputed scenario for countywide PM₁₀. All other inputs
            stay fixed.
          </p>
          <div className="between controls">
            <select
              aria-label="Assumption"
              value={family}
              onChange={(e) => set(e.target.value)}
            >
              {Object.entries(scenarios).map(([k, label]) => (
                <option key={k} value={k}>
                  {label}
                </option>
              ))}
            </select>
            <div className="tabs" role="group" aria-label="Change">
              {["minus", "plus"].map((d) => (
                <button
                  key={d}
                  aria-pressed={dir === d}
                  onClick={() => choose(d)}
                >
                  {wet
                    ? d === "minus"
                      ? "10 fewer"
                      : "10 more"
                    : d === "minus"
                      ? "10% less"
                      : "10% more"}
                </button>
              ))}
            </div>
          </div>
          {[x.reference, x.mass].map((v, i) => (
            <div className="experiment" key={i}>
              <div className="between">
                <b>{i ? "Scenario" : "Baseline"}</b>
                {fmt(v)} tons/yr
              </div>
              <Bar
                v={+v}
                max={Math.max(+x.mass, +x.reference) * 1.05}
                color={i ? "#0b7061" : "#97b4a8"}
              />
            </div>
          ))}
        </section>
        <aside className="tone" aria-live="polite">
          <div className="eyebrow">Change in countywide PM₁₀</div>
          <div className="big">{signed(x.relative_pct)}</div>
          <p>
            {x.title} · {x.original} → {x.modified} {x.parameter_unit}. Change
            of {+x.signed > 0 ? "+" : ""}
            {fmt(x.signed)} US short tons/year.
          </p>
          <p>
            This experiment uses the engineering equation baseline. It tests
            sensitivity and makes no prediction.
          </p>
          <Go to="/checks">Compare with printed totals</Go>
        </aside>
      </div>
      <details>
        <summary>Exact calculation, equation and inputs</summary>
        <p>
          {local.annual_vmt_million} × {local.pm10_lb_per_million_vmt} ÷ 2,000 ={" "}
          {local.mass} US short tons/year. The same Table 5 PM₁₀ factor applies
          in all four regions.
        </p>
        <p>
          {method.allocation}. The equation recomputes the factor from surface
          silt, average fleet weight and a correction for rainy days. Table 5
          already includes that adjustment.
        </p>
        <p>
          {method.engineering_equation}. Silt is in grams per square meter and
          weight in US short tons per vehicle. The Local silt proxy, statewide
          fleet weight and county rainfall limit local accuracy.
        </p>
        <p>
          {x.scenario} · {x.reference} → {x.mass} US short tons/year.{" "}
          {x.interpretation}.
        </p>
      </details>
      <details>
        <summary>How does the model estimate PM₂.₅?</summary>
        <p>
          {method.conversion} This fine share applies only to modeled road dust.
          Outdoor measurements include many sources.
        </p>
      </details>
    </>
  );
}
export function Checks() {
  const size = useSize();
  const state = useData(
    "inventory",
    useCallback((r: Reader) => checkLoad(r, size), [size]),
  );
  if (!state.data)
    return (
      <>
        <Title topic="Data checks" head="Where do estimates differ?" toggle>
          CEII estimates compared with CARB printed totals.
        </Title>
        <Pending {...state} />
      </>
    );
  const { rows, totals, countyRows, regional, findings, method } =
    state.data.value;
  const evidence = (scope: string) =>
    findings
      .filter((f) => f.scope === scope)
      .map((f) => (
        <p key={f.code}>
          <b>
            {f.code} · {f.result} · {f.severity}
          </b>{" "}
          {f.detail}{" "}
          {f.evidence !== null && (
            <>
              {f.evidence} {f.unit}.{" "}
            </>
          )}
          {f.source}. {f.follow_up}
        </p>
      ));
  return (
    <>
      <CheckChart
        rows={rows}
        details={
          <Differences label="Table 5 versus printed totals" rows={rows} />
        }
      />
      <details>
        <summary>Why are there four different county totals?</summary>
        <Table
          label="County totals"
          heads={["Source and basis", pm(size) + " · US short tons/year"]}
          rows={totals.map((x) => [
            nameOf(x.basis),
            fmt(x.mass, x.path ? 6 : 2),
          ])}
        />
        <p>
          Displayed cells and printed totals can round differently. The rounding
          bounds of 0.100 tons countywide and 0.025 per region apply only to
          this CARB comparison.
        </p>
        <Differences
          label="CARB rounding check"
          rows={[...countyRows, ...regional].filter((x) => !x.path)}
        />
        <details>
          <summary>Compare all model residuals</summary>
          <Differences
            label="All model differences"
            rows={[...countyRows, ...regional].filter((x) => x.path)}
          />
        </details>
      </details>
      <details>
        <summary>How comparable are the monitors?</summary>
        <p>
          Sampling schedules, valid days and exclusions vary. Road dust
          estimates cannot explain site readings.{" "}
          <Go to="/sources">Review reported coverage</Go>
        </p>
      </details>
      <details>
        <summary>Riverside findings and follow-up</summary>
        {[...new Set(findings.map((f) => f.scope))]
          .filter((s) => s !== "LT/ED")
          .map((s) => (
            <details key={s}>
              <summary>{s}</summary>
              {evidence(s)}
            </details>
          ))}
      </details>
      <details>
        <summary>Separate worked example · El Dorado County</summary>
        <p>
          {method.external_example} Rounding alone cannot explain the Major
          difference under the tested assumptions.
        </p>
        {evidence("LT/ED")}
      </details>
    </>
  );
}

export function CheckChart({
  rows,
  summary,
  details,
}: {
  rows: Pick<
    Comparison,
    | "basin"
    | "district"
    | "calculated"
    | "signed"
    | "reference"
    | "relative_pct"
  >[];
  summary?: ReactNode;
  details: ReactNode;
}) {
  const size = useSize();
  const a = rows[0]!,
    b = rows[1]!,
    county = rows.at(-1)!;
  const max = Math.max(
    25,
    ...rows.map((x) => Math.ceil(Math.abs(Number(x.relative_pct)))),
  );
  const opposite = +a.signed * +b.signed < 0;
  return (
    <>
      <Title
        topic="Data checks"
        head="Close county totals can hide regional gaps."
        toggle
      >
        The {pm(size)} estimate differs from the printed regional sum by{" "}
        {signed(county.relative_pct, import.meta.env.MODE === "public" ? 4 : 2)}
        .{" "}
        {opposite &&
          "In two smaller regions, differences in opposite directions partly cancel."}
      </Title>
      {summary}
      <div className="story">
        <section className="sheet pad">
          <h2>Where do estimates differ?</h2>
          <div className="keys residual">
            <span>Below CARB</span>
            <span>Above CARB</span>
          </div>
          {rows.map((x) => (
            <div className="delta" key={region(x)}>
              <span>{region(x)}</span>
              <div className="axis" aria-hidden>
                {x.relative_pct !== null && (
                  <i
                    style={{
                      [+x.relative_pct < 0 ? "right" : "left"]: "50%",
                      width: (50 * Math.abs(+x.relative_pct)) / max + "%",
                      background: +x.relative_pct < 0 ? "#417796" : "#c17438",
                    }}
                  />
                )}
              </div>
              <b>{signed(x.relative_pct)}</b>
            </div>
          ))}
          <small>
            The center line marks agreement. Each bar compares CEII Table 5 with
            the printed total for that area. Scale runs from −{fmt(max, 0)}% to
            +{fmt(max, 0)}%.
          </small>
          <details>
            <summary>See the numbers behind the gaps</summary>
            <p>
              {pm(size)} · US short tons/year. Signed differences subtract the
              reference. Each percentage uses that reference.
            </p>
            {details}
          </details>
        </section>
        <aside className="tone">
          <div className="eyebrow">Why it matters</div>
          <h2>Same travel share, different totals</h2>
          <p>
            The two Mojave Desert basin entries each receive a rounded 2% of
            travel in Table 3. CEII estimates {fmt(a.calculated)} and{" "}
            {fmt(b.calculated)} US short tons/year. CARB prints{" "}
            {fmt(a.reference)} and {fmt(b.reference)}.
          </p>
          <p>
            More precise inputs could help explain the gap. Its cause is still
            unknown. Each label pairs an air basin with a district.
          </p>
          <Go to="/sources">See the underlying reports</Go>
        </aside>
      </div>
    </>
  );
}
