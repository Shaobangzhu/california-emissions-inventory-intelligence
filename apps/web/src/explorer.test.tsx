import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { rank } from "./ranking";
import { type Site, stations } from "./contracts";
import { Conflict, download, Reader, select } from "./api";
import { signed } from "./ui";
import { MapPanel } from "./MapPanel";
import { Overview } from "./Overview";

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
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

it("retains zero, tied ranks and the single-value scale", () => {
  const fine = rank(sites, "PM2.5", "mean");
  expect(fine.reported.map((x) => x.rank)).toEqual([1, 1, 1]);
  expect(fine.points.filter((x) => x.rank === null)).toHaveLength(3);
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
      explore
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
