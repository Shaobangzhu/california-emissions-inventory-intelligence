import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { rank } from "./ranking";
import { type Site, stations } from "./contracts";
import { Conflict, download, Reader, select } from "./api";
import { signed } from "./ui";
import { MapPanel } from "./MapPanel";
import type { Frame } from "./StationMarks";
import * as wind from "./wind";
import { StrictMode } from "react";
import { Monitoring, Overview } from "./Overview";

const sdk = vi.hoisted(() => ({ mount: vi.fn() }));
vi.mock("./arc", () => sdk);
const sites: Site[] = Array.from({ length: 6 }, (_, i) => ({
  name: "Fiction " + i,
  area: "Test",
  aqs: "06065998" + i,
  lat: "33." + (i + 1),
  lon: "-116." + i,
  datum: "WGS84",
  record: "00000.html",
  pm10: {
    state: "reported",
    days: i + 1,
    mean: String(i),
    peak: String(12 - i),
  },
  pm25:
    i < 3
      ? { state: "reported", days: 5, mean: "0", peak: "1" }
      : { state: "unreported" },
}));
const pin = {
  mode: "local_preview" as const,
  publication_authorized: false as const,
  version: "b".repeat(64),
};
const sample = {
  ...pin,
  sites,
  registry: pin.version,
  county_sha256: pin.version,
  unit: "µg/m³",
  geoid: "06065",
  year: 2023,
  method: "Test",
  rights: "Test",
  source: "Test",
  geography: "Test",
  qualifications: "Test",
  boundary: [
    [-117, 33],
    [-116, 33],
    [-116, 34],
    [-117, 33],
  ],
};
const fetchMock = vi.fn<typeof fetch>();
beforeEach(() => {
  sdk.mount.mockReset();
  vi.stubEnv("VITE_API_BASE_URL", "http://127.0.0.1:8000");
  vi.stubEnv("VITE_ARCGIS_API_KEY", "");
  vi.stubGlobal("fetch", fetchMock.mockReset());
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

it("retains zero, tied ranks and the single-value scale", () => {
  const fine = rank(sites, "PM2.5", "mean");
  expect(fine.reported.map((x) => x.rank)).toEqual([1, 1, 1]);
  expect(fine.points.filter((x) => x.rank === null)).toHaveLength(3);
  expect(fine.points.map((p) => p.relative)).toEqual([
    0.5,
    0.5,
    0.5,
    null,
    null,
    null,
  ]);
  const mean = rank(sites, "PM10", "mean").points;
  expect(mean[0]).toMatchObject({ token: "0", relative: 0, color: "#187b79" });
  expect(mean[5]).toMatchObject({ token: "5", relative: 1, color: "#b9344b" });
  expect(rank(sites, "PM10", "peak").points[0]?.relative).toBe(1);
  expect(
    rank(sites.slice(0, 1), "PM10", "mean").reported[0]?.color,
  ).toBeTruthy();
  expect(signed(null)).toContain("zero reference");
  expect(signed("-3")).toBe("-3.00%");
  expect(signed("0")).toBe("0.00%");
});
it("checks coverage, metadata and duplicate sites", () => {
  expect(stations.safeParse(sample).success).toBe(true);
  for (const bad of [
    { sites: [sites[0], ...sites.slice(0, -1)] },
    { year: 2024 },
    { unit: "tons" },
    { publication_authorized: true },
  ]) {
    expect(stations.safeParse({ ...sample, ...bad }).success).toBe(false);
  }
});
it("links both controls and the chart despite independent inventory failure", async () => {
  fetchMock.mockImplementation(async (input) =>
    String(input).includes("inventory")
      ? Response.json({ error: "database_unavailable" }, { status: 503 })
      : Response.json(String(input).endsWith("status") ? pin : sample),
  );
  render(
    <MemoryRouter>
      <Overview />
    </MemoryRouter>,
  );
  const user = userEvent.setup();
  await screen.findByText(/Database unavailable/);
  expect(
    (await screen.findByRole("heading", { level: 1, name: /Fiction 5/ }))
      .textContent,
  ).toMatch(/Fiction 5/);
  const marker = screen.getByRole("button", { name: "Fiction 3, 3" });
  marker.focus();
  await user.keyboard("{Enter}");
  expect(
    document.querySelector(".rank[aria-pressed=true]")?.textContent,
  ).toContain("Fiction 3");
  await user.selectOptions(screen.getByLabelText("Measurement"), "peak");
  expect(document.querySelector(".rank")?.textContent).toContain("Fiction 0");
  await user.click(screen.getByRole("button", { name: "PM2.5" }));
  expect(document.querySelector(".detail")?.textContent).toContain(
    "Selected Fiction 0",
  );
  expect(
    document.querySelector(".rank .track span")?.getAttribute("style"),
  ).toContain("100%");
});
it("rejects status and read identity mismatches", async () => {
  const signal = new AbortController().signal;
  fetchMock.mockResolvedValueOnce(
    Response.json({ ...pin, dataset: pin.version, run: pin.version }),
  );
  await expect(select("inventory", signal)).rejects.toThrow(Conflict);
  fetchMock.mockResolvedValueOnce(
    Response.json({ ...sample, version: "a".repeat(64) }),
  );
  await expect(
    new Reader("monitoring", pin, signal).get("stations", stations),
  ).rejects.toThrow(Conflict);
});
it("blocks failed, mismatched, and cancelled attachments", async () => {
  const id = { ...pin, dataset: "a".repeat(64), run: "c".repeat(64) };
  const controller = new AbortController();
  const reader = new Reader("inventory", id, controller.signal);
  const save = () => download(reader, "json", {}, controller.signal);
  fetchMock.mockResolvedValueOnce(
    Response.json({ error: "inventory_unavailable" }, { status: 503 }),
  );
  await expect(save()).rejects.toThrow(/verified/);
  fetchMock.mockResolvedValueOnce(Response.json([]));
  await expect(save()).rejects.toThrow(/incomplete/);
  fetchMock.mockResolvedValueOnce(
    Response.json(Array(4).fill({ ...id, run: pin.version }), {
      headers: {
        "Content-Disposition": 'attachment; filename="ceii-roads.json"',
      },
    }),
  );
  await expect(save()).rejects.toThrow(Conflict);
  controller.abort();
  fetchMock.mockRejectedValueOnce(controller.signal.reason);
  await expect(save()).rejects.toThrow(/abort/i);
});
it("catches SDK rejection and releases the next mount", async () => {
  const fail = vi.fn();
  vi.stubEnv("VITE_ARCGIS_API_KEY", "fictional");
  const update = vi.fn();
  sdk.mount
    .mockRejectedValueOnce(new Error("fictional"))
    .mockResolvedValueOnce({ update });
  const panel = (
    <MapPanel
      choose={vi.fn()}
      selected={sites[0]!.aqs}
      points={rank(sites, "PM10", "peak").points}
      boundary={sample.boundary}
      surface="map"
      haze
      fail={fail}
    />
  );
  const first = render(panel);
  await waitFor(() => expect(fail).toHaveBeenCalledOnce());
  first.unmount();
  const next = render(panel);
  await waitFor(() => expect(update).toHaveBeenCalledOnce());
  next.unmount();
  expect(sdk.mount.mock.calls[1]![3].aborted).toBe(true);
});

it("coalesces duplicate reads and discards a late generation", async () => {
  const controller = new AbortController();
  const client = new Reader("monitoring", pin, controller.signal);
  const deferred = Promise.withResolvers<Response>();
  fetchMock.mockReturnValueOnce(deferred.promise);
  const reads = [
    client.get("stations", stations),
    client.get("stations", stations),
  ];
  expect(fetchMock).toHaveBeenCalledTimes(1);
  controller.abort();
  deferred.resolve(Response.json(sample));
  const results = await Promise.allSettled(reads);
  expect(results.map((x) => x.status)).toEqual(["rejected", "rejected"]);
});

it("accepts private research data and rejects mode changes and downloads", async () => {
  const id = { ...pin, mode: "private_demo" as const };
  const signal = new AbortController().signal;
  const reader = new Reader("monitoring", id, signal);
  fetchMock.mockResolvedValueOnce(Response.json({ ...sample, ...id }));
  expect((await reader.get("stations", stations)).mode).toBe("private_demo");
  fetchMock.mockResolvedValueOnce(Response.json(sample));
  await expect(reader.get("stations", stations)).rejects.toThrow(Conflict);
  await expect(download(reader, "csv", {}, signal)).rejects.toThrow();
  expect(fetchMock).toHaveBeenCalledTimes(2);
  expect(stations.safeParse({ ...sample, mode: "public" }).success).toBe(false);
});

function monitoring(autoScene = false) {
  vi.stubEnv("VITE_ARCGIS_API_KEY", "fictional");
  const app = render(
    <StrictMode>
      <MemoryRouter>
        <Monitoring autoScene={autoScene} data={stations.parse(sample)} />
      </MemoryRouter>
    </StrictMode>,
  );
  const user = userEvent.setup();
  const button = (name: string | RegExp) =>
    screen.getByRole("button", { name });
  return { ...app, user, button };
}

it("opens 3D directly and focuses only explicit choices, including repeated and hollow pins", async () => {
  const note = "Terrain vertically exaggerated 6× for visualization.";
  const original = structuredClone(sites);
  const session = { focus: vi.fn(), update: vi.fn() };
  sdk.mount.mockImplementation(
    async (_host, points, _choose, _signal, _fail, _key, scene, project) => {
      expect(scene).toBe(true);
      project({
        w: 800,
        h: 400,
        positions: points.map(({ site }: { site: Site }, i: number) => ({
          aqs: site.aqs,
          x: 100 * i + 80,
          y: 200,
        })),
      });
      return session;
    },
  );
  const { user, button, container, unmount } = monitoring();
  const haze = () => container.querySelectorAll(".stationHaze");
  expect(screen.queryByText(note)).toBeNull();
  const ranking = container.querySelector(".ranking")!.textContent;
  expect(haze()).toHaveLength(6);
  expect(fetchMock).not.toHaveBeenCalled();
  expect(sdk.mount).not.toHaveBeenCalled();
  await user.click(button("View in 3D"));
  await screen.findByRole("button", { name: "Reset north" });
  expect(screen.getByText(note)).toBeTruthy();
  expect(
    screen.getByText(
      "Haze compares station readings. No pollution spread is modeled.",
    ),
  ).toBeTruthy();
  expect(container.querySelector(".ranking")!.textContent).toBe(ranking);
  expect(sdk.mount.mock.calls[0]![1]).toEqual(
    rank(original, "PM10", "mean").points,
  );
  expect(session.focus).not.toHaveBeenCalled();
  await user.click(container.querySelectorAll(".rank")[1]!);
  expect(session.focus).toHaveBeenCalledWith(sites[4]!.aqs);
  await user.click(button("Fiction 4, 4"));
  expect(session.focus).toHaveBeenCalledTimes(2);
  await user.click(button("Station haze"));
  expect(haze()).toHaveLength(0);
  await user.selectOptions(screen.getByLabelText("Measurement"), "peak");
  expect(container.querySelector(".detail")?.textContent).toContain(
    "Fiction 4 · 8",
  );
  await user.click(button("PM2.5"));
  expect(container.querySelector(".detail")?.textContent).toContain(
    "Selected Fiction 0",
  );
  await user.click(button("Station haze"));
  expect(haze()).toHaveLength(3);
  expect(session.focus).toHaveBeenCalledTimes(2);
  await user.click(button("Fiction 5, unreported"));
  expect(session.focus).toHaveBeenLastCalledWith(sites[5]!.aqs);
  expect(
    container.querySelector(".missing[aria-pressed=true]")?.textContent,
  ).toBe("Fiction 5");
  expect(container.querySelector(".detail")?.textContent).toContain(
    "Unreported",
  );
  expect(container.querySelector(".detail")?.textContent).not.toContain("Rank");
  expect(sdk.mount).toHaveBeenCalledOnce();
  await user.click(button("Return to locator"));
  expect(screen.queryByText(note)).toBeNull();
  expect(session.update.mock.calls.at(-1)![0]).toEqual(
    rank(original, "PM2.5", "peak").points,
  );
  expect(screen.getByLabelText(/Local station locator/)).toBeTruthy();
  expect(sdk.mount.mock.calls[0]![3].aborted).toBe(true);
  unmount();
});

it("restores the live 2D surface and ignores events and completion from the abandoned scene", async () => {
  const deferred = Promise.withResolvers<{ update: () => void }>();
  const late = { update: vi.fn() };
  const live = { update: vi.fn() };
  sdk.mount
    .mockResolvedValueOnce(live)
    .mockReturnValueOnce(deferred.promise)
    .mockResolvedValueOnce(live);
  const { user, button, container, unmount } = monitoring();
  await user.click(button(/Explore in ArcGIS/));
  await waitFor(() => expect(live.update).toHaveBeenCalled());
  await user.click(button("View in 3D"));
  await waitFor(() => expect(sdk.mount).toHaveBeenCalledTimes(2));
  expect(sdk.mount.mock.calls[0]![3].aborted).toBe(true);
  const scene = sdk.mount.mock.calls[1]!;
  await user.click(button("View in 2D"));
  await waitFor(() => expect(sdk.mount).toHaveBeenCalledTimes(3));
  expect(screen.queryByText(/Terrain vertically exaggerated/)).toBeNull();
  expect(scene[3].aborted).toBe(true);
  expect(sdk.mount.mock.calls.map((call) => call[6])).toEqual([
    false,
    true,
    false,
  ]);
  await act(async () => {
    scene[2](sites[1]!.aqs);
    scene[4]();
    deferred.resolve(late);
  });
  expect(late.update).not.toHaveBeenCalled();
  expect(container.querySelector(".detail")?.textContent).toContain(
    "Fiction 5",
  );
  expect(container.querySelectorAll(".arcHost")).toHaveLength(1);
  unmount();
  expect(sdk.mount.mock.calls[2]![3].aborted).toBe(true);
});

it("bounds stalled 3D initialization and waits for an explicit retry", async () => {
  const deferred = Promise.withResolvers<void>();
  sdk.mount
    .mockReturnValueOnce(deferred.promise)
    .mockRejectedValueOnce(new Error("denied"));
  const { button } = monitoring();
  vi.useFakeTimers();
  try {
    await act(async () => button("View in 3D").click());
    await vi.dynamicImportSettled();
    await act(async () => vi.advanceTimersByTimeAsync(30000));
    expect(sdk.mount.mock.calls[0]![3].aborted).toBe(true);
    expect(screen.getByRole("alert").textContent).toContain("local locator");
    expect(button("Retry 3D")).toBeTruthy();
    await act(async () => {
      deferred.resolve();
      await vi.advanceTimersByTimeAsync(60000);
    });
    expect(sdk.mount).toHaveBeenCalledOnce();
    await act(async () => button("Retry 3D").click());
    await vi.dynamicImportSettled();
    expect(sdk.mount.mock.calls[1]![6]).toBe(true);
    expect(screen.getByLabelText(/Local station locator/)).toBeTruthy();
  } finally {
    vi.useRealTimers();
  }
});

it("keeps private wind opt-in and handles missing, changed and timed-out fields", async () => {
  sdk.mount.mockResolvedValue({ update: vi.fn(), setWind: vi.fn() });
  const { user, button } = monitoring();
  const name = "Santa Ana Winds";
  expect(screen.queryByRole("button", { name })).toBeNull();
  await user.click(button("View in 3D"));
  await screen.findByRole("button", { name: "Reset north" });
  expect(fetchMock).not.toHaveBeenCalled();
  expect(button(name).getAttribute("aria-pressed")).toBe("false");
  fetchMock
    .mockResolvedValueOnce(new Response(null, { status: 404 }))
    .mockResolvedValueOnce(new Response("{}"))
    .mockRejectedValueOnce(new DOMException("Timed out", "TimeoutError"));
  for (let i = 0; i < 3; i++) {
    await user.click(button(name));
    expect(await screen.findByText(/Wind unavailable/)).toBeTruthy();
    expect(button("Station haze").getAttribute("aria-pressed")).toBe("true");
    expect(button(name).getAttribute("aria-pressed")).toBe("false");
  }
  expect(fetchMock).toHaveBeenCalledTimes(3);
  expect(sdk.mount).toHaveBeenCalledOnce();
  await user.click(button("View in 2D"));
  expect(screen.queryByRole("button", { name })).toBeNull();
  expect(screen.queryByText(/Wind unavailable/)).toBeNull();
});

const field: wind.Wind = {
  west: -118,
  south: 33,
  step: 2,
  width: 2,
  height: 2,
  uvCms: [500, 0, 500, 0, 500, 0, 500, 0],
};

it("leans only reported wisps in screen pixels without changing station readings or anchors", async () => {
  const load = vi.spyOn(wind, "loadWind").mockResolvedValue(field);
  const reset = vi.fn();
  let width = 840;
  const draw = (project: (frame: Frame) => void, enabled: boolean) =>
    project({
      w: width,
      h: 400,
      positions: sites.map(({ aqs }, i) => ({
        aqs,
        x: i === 0 ? 70 : i === 1 ? 100 : 150 * i,
        y: 200,
        lean: enabled
          ? {
              x: i === 0 ? -1 : i === 2 ? 0 : 1,
              y: i === 2 ? -1 : 0,
              speed: 12,
            }
          : undefined,
      })),
      streams: enabled
        ? [{ id: 1, path: "M100 200L200 200", duration: 2 }]
        : undefined,
    });
  sdk.mount.mockImplementation(
    async (_host, _points, _choose, _signal, _fail, _key, _scene, project) => {
      draw(project, false);
      return {
        reset,
        update: vi.fn(),
        setWind: (w?: wind.Wind) => draw(project, !!w),
      };
    },
  );
  const { user, button, container, unmount } = monitoring();
  await user.click(button("View in 3D"));
  await screen.findByRole("button", { name: "Reset north" });
  const toggle = button("Santa Ana Winds");
  const haze = () => Array.from(container.querySelectorAll(".stationHaze"));
  const ranks = () => container.querySelector(".ranking")?.innerHTML;
  const pins = () =>
    Array.from(container.querySelectorAll("[data-pin]"), (p) => p.outerHTML);
  const symbols = () =>
    haze().map((g) => [
      g.getAttribute("transform"),
      g.getAttribute("opacity"),
      g.querySelector("radialGradient")?.outerHTML,
      ...Array.from(g.querySelectorAll("ellipse"), (el) => el.outerHTML),
    ]);
  const baseline = { ranks: ranks(), pins: pins(), symbols: symbols() };
  expect(
    Array.from(
      container.querySelectorAll(".stationHaze:first-of-type ellipse"),
      (el) => el.getAttribute("cy"),
    ),
  ).toEqual(["-12", "-29", "-24", "-43"]);
  expect(container.querySelector(".stationHaze [style]")).toBeNull();
  toggle.focus();
  await user.keyboard("{Enter}");
  await screen.findByText(/Santa Ana Winds · Oct 30, 2023, 8 AM PDT/);
  expect(toggle.getAttribute("aria-pressed")).toBe("true");
  expect(container.querySelector(".windNote")?.textContent).toContain(
    "No pollutant dispersion is modeled",
  );
  expect(container.querySelector(".windNote")?.textContent).toContain(
    "do not describe this hour",
  );
  expect(container.querySelector(".windNote")?.textContent).toContain(
    "without a travel time scale",
  );
  expect(
    screen.getByRole("link", { name: "NOAA HRRR" }).getAttribute("href"),
  ).toBe("https://rapidrefresh.noaa.gov/hrrr/");
  expect(
    screen.getByRole("link", { name: "NWS event" }).getAttribute("href"),
  ).toContain("weather.gov/media/sgx/documents/weatherhistory.pdf#page=175");
  expect(symbols()).toEqual(baseline.symbols);
  expect(pins()).toEqual(baseline.pins);
  expect(ranks()).toBe(baseline.ranks);
  function offsets(index: number) {
    const g = haze()[index];
    if (!g) throw Error("Missing haze");
    const [sx = 1, sy = 1] =
      g
        .getAttribute("transform")
        ?.split("scale(")[1]
        ?.split(")")[0]
        ?.split(" ")
        .map(Number) ?? [];
    return Array.from(g.querySelectorAll("g"), (wisp) => {
      const [dx = 0, dy = 0] =
        wisp.style.transform.match(/-?[\d.]+/g)?.map(Number) ?? [];
      return [dx * sx, dy * sy];
    });
  }
  expect(offsets(0)).toEqual([
    [-1.5, 0],
    [expect.closeTo(-3.3), 0],
    [-6, 0],
  ]);
  expect(offsets(1).at(-1)?.[0]).toBeCloseTo(6);
  expect(offsets(2).at(-1)?.[1]).toBeCloseTo(-17);
  expect(offsets(3).at(-1)?.[0]).toBeCloseTo(17);
  const pulse = container.querySelector(".windPulse");
  expect(pulse).toBeTruthy();
  await user.click(button("Expand map"));
  await user.click(button("Reset extent"));
  expect(reset).toHaveBeenCalledOnce();
  await user.click(button("Close expanded map"));
  await user.click(button("Station haze"));
  expect(haze()).toHaveLength(0);
  expect(container.querySelector(".windNote")?.textContent).not.toContain(
    "Haze",
  );
  await user.click(button("PM2.5"));
  await user.selectOptions(screen.getByLabelText("Measurement"), "peak");
  await user.click(button("Station haze"));
  expect(haze()).toHaveLength(3);
  for (const site of sites.slice(3))
    expect(container.querySelector("#haze-" + site.aqs)).toBeNull();
  expect(container.querySelector(".windPulse")).toBe(pulse);
  expect(load).toHaveBeenCalledOnce();
  await user.click(button("PM10"));
  await user.selectOptions(screen.getByLabelText("Measurement"), "mean");
  await user.click(toggle);
  expect(symbols()).toEqual(baseline.symbols);
  for (const wisp of container.querySelectorAll<SVGGElement>(
    ".stationHaze > g",
  ))
    expect(wisp.style.transform).toBe("");
  expect(container.querySelector(".windFlow")).toBeNull();
  expect(load.mock.calls[0]?.[0].aborted).toBe(true);
  width = 375;
  await user.click(toggle);
  await waitFor(() => expect(haze()).toHaveLength(3));
  expect(offsets(2).at(-1)?.[1]).toBeCloseTo(-17 * 0.68);
  unmount();
  expect(load.mock.calls[1]?.[0].aborted).toBe(true);
});

it("retries with haze off and detaches the loaded field before re-entering 3D", async () => {
  const load = vi
    .spyOn(wind, "loadWind")
    .mockRejectedValueOnce(Error("Offline"))
    .mockResolvedValue(field);
  const setWind = vi.fn();
  sdk.mount.mockResolvedValue({ update: vi.fn(), setWind });
  const { user, button, container } = monitoring();
  await user.click(button("Station haze"));
  await user.click(button("View in 3D"));
  await screen.findByRole("button", { name: "Reset north" });
  const toggle = button("Santa Ana Winds");
  await user.click(toggle);
  await screen.findByText(/Wind unavailable/);
  expect(container.querySelector(".legend")?.textContent).not.toContain("Haze");
  await user.click(toggle);
  await waitFor(() => expect(setWind).toHaveBeenCalledWith(field));
  expect(button("Station haze").getAttribute("aria-pressed")).toBe("false");
  await user.click(button("View in 2D"));
  expect(setWind).toHaveBeenLastCalledWith(undefined);
  expect(container.querySelector(".windNote")).toBeNull();
  await user.click(button("View in 3D"));
  await screen.findByRole("button", { name: "Reset north" });
  expect(button("Santa Ana Winds").getAttribute("aria-pressed")).toBe("true");
  await waitFor(() => expect(setWind).toHaveBeenLastCalledWith(field));
  expect(load).toHaveBeenCalledTimes(3);
  expect(setWind).toHaveBeenCalledTimes(3);
});

it("discards late wind loads after toggle-off, 2D and scene failure", async () => {
  const pending = Promise.withResolvers<wind.Wind>();
  const load = vi.spyOn(wind, "loadWind").mockReturnValue(pending.promise);
  const setWind = vi.fn();
  sdk.mount.mockResolvedValue({ update: vi.fn(), setWind });
  const { user, button, container } = monitoring();
  const name = "Santa Ana Winds";
  for (const exit of [name, "View in 2D", "failure"]) {
    if (!screen.queryByRole("button", { name }))
      await user.click(button("View in 3D"));
    await screen.findByRole("button", { name: "Reset north" });
    if (exit !== "failure") await user.click(button(name));
    expect(button(name).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByText(/Loading historical wind/)).toBeTruthy();
    if (exit === "failure")
      await act(async () => sdk.mount.mock.calls.at(-1)?.[4]());
    else await user.click(button(exit));
    expect(load.mock.calls.at(-1)?.[0].aborted).toBe(true);
  }
  await act(async () => pending.resolve(field));
  expect(setWind).not.toHaveBeenCalled();
  expect(container.querySelector(".windNote")).toBeNull();
  expect(screen.getByRole("alert").textContent).toContain("local locator");
});

it("starts one public scene under StrictMode and waits for readiness before loading wind", async () => {
  vi.stubEnv("MODE", "public");
  fetchMock.mockResolvedValueOnce(
    Response.json({ arcgisApiKey: "x".repeat(48) }),
  );
  const pending = Promise.withResolvers<{
    update: () => void;
    setWind: () => void;
  }>();
  sdk.mount.mockReturnValueOnce(pending.promise);
  const load = vi.spyOn(wind, "loadWind").mockResolvedValue(field);
  const { button, container, unmount } = monitoring(true);
  expect(screen.getByText("Loading 3D terrain…")).toBeTruthy();
  expect(container.querySelectorAll(".rank")).toHaveLength(6);
  expect(screen.queryByRole("button", { name: "Fiction 5, 5" })).toBeNull();
  expect(button("Station haze").getAttribute("aria-pressed")).toBe("true");
  expect(button("Santa Ana Winds").getAttribute("aria-pressed")).toBe("true");
  await waitFor(() => expect(sdk.mount).toHaveBeenCalledOnce());
  expect(fetchMock).toHaveBeenCalledOnce();
  expect(fetchMock).toHaveBeenCalledWith(
    "/runtime.json",
    expect.objectContaining({ credentials: "omit", cache: "no-store" }),
  );
  expect(sdk.mount.mock.calls[0]![6]).toBe(true);
  expect(load).not.toHaveBeenCalled();
  const setWind = vi.fn();
  await act(async () => pending.resolve({ update: vi.fn(), setWind }));
  expect(load).toHaveBeenCalledOnce();
  expect(setWind).toHaveBeenCalledExactlyOnceWith(field);
  unmount();
  expect(load.mock.calls[0]![0].aborted).toBe(true);
  expect(sdk.mount.mock.calls[0]![3].aborted).toBe(true);
});

it("keeps public wind and haze choices through analysis changes and rapid surface switches", async () => {
  const load = vi.spyOn(wind, "loadWind").mockResolvedValue(field);
  const setWind = vi.fn();
  sdk.mount.mockResolvedValue({ update: vi.fn(), setWind });
  const { user, button, unmount } = monitoring(true);
  await screen.findByText(/Santa Ana Winds · Oct/);
  await user.click(button("Santa Ana Winds"));
  await user.click(button("Station haze"));
  await user.click(button("PM2.5"));
  await user.selectOptions(screen.getByLabelText("Measurement"), "peak");
  expect(sdk.mount).toHaveBeenCalledOnce();
  await user.click(button("View in 2D"));
  await user.click(button("View in 3D"));
  await screen.findByRole("button", { name: "Reset north" });
  expect(
    sdk.mount.mock.calls.map((call) => [call[6], call[3].aborted]),
  ).toEqual([
    [true, true],
    [false, true],
    [true, false],
  ]);
  expect(button("Santa Ana Winds").getAttribute("aria-pressed")).toBe("false");
  expect(button("Station haze").getAttribute("aria-pressed")).toBe("false");
  expect(load).toHaveBeenCalledOnce();
  const late = Promise.withResolvers<wind.Wind>();
  load.mockReturnValueOnce(late.promise);
  await user.click(button("Santa Ana Winds"));
  unmount();
  expect(load.mock.calls[1]![0].aborted).toBe(true);
  await act(async () => late.resolve(field));
  expect(setWind).toHaveBeenLastCalledWith(undefined);
});
