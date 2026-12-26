import { expect, it, vi } from "vitest";
import { webcrypto } from "node:crypto";
import {
  advance,
  direction,
  loadWind,
  movingStreams,
  stationLean,
  streamlines,
  visualVelocity,
} from "./wind";
const g = {
  west: -117,
  south: 33,
  width: 2,
  height: 2,
  step: 1,
  uvCms: [-300, -400, -300, -400, -300, -400, -300, -400],
};
const p = { lon: -116.5, lat: 33.5 };
it("rejects a valid but unpinned field before use", async () => {
  vi.stubGlobal("crypto", webcrypto);
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json(g)));
  try {
    await expect(loadWind(new AbortController().signal)).rejects.toThrow(
      "Wind version mismatch",
    );
  } finally {
    vi.unstubAllGlobals();
  }
});
it("follows east/north components downwind and clips at field edges", () => {
  expect(direction(g, p)).toEqual({ east: -0.6, north: -0.8, speed: 5 });
  expect(advance(g, p, 500)!.lon).toBeLessThan(p.lon);
  expect(advance(g, p, 500)!.lat).toBeLessThan(p.lat);
  expect(direction(g, { ...p, lat: 32 })).toBeUndefined();
  expect(
    direction({ ...g, uvCms: [200, 0, 200, 0, -200, 0, -200, 0] }, p),
  ).toBeUndefined();
});
it("uses the supplied scene projection and skips invisible terrain", () => {
  const paths = streamlines(
    g,
    400,
    400,
    100,
    () => p,
    (q) => ({
      x: 200 + (q.lon - p.lon) * 1000,
      y: 200 - (q.lat - p.lat) * 1000,
    }),
  );
  expect(paths.length).toBeGreaterThan(0);
  expect(paths[0]?.path).toMatch(/^M200.0 200.0L19/);
  expect(
    streamlines(
      g,
      400,
      400,
      100,
      () => p,
      () => undefined,
    ),
  ).toEqual([]);
});

function uniform(east: number, north: number) {
  return { ...g, uvCms: Array(4).fill([east, north]).flat() };
}

it("interpolates signed components in cm/s before normalizing", () => {
  const field = { ...g, uvCms: [100, 0, 500, 0, 100, 400, 500, 800] };
  const sample = direction(field, { lon: -116.75, lat: 33.75 });
  expect(sample?.speed).toBeCloseTo(4.25);
  expect(sample?.east).toBeCloseTo(2 / 4.25);
  expect(sample?.north).toBeCloseTo(3.75 / 4.25);
  expect(direction(uniform(100, 0), p)).toEqual({
    east: 1,
    north: 0,
    speed: 1,
  });
  expect(direction(uniform(0, 200), p)).toEqual({
    east: 0,
    north: 1,
    speed: 2,
  });
  expect(direction(field, { lon: -116, lat: 34 })?.speed).toBeCloseTo(
    Math.hypot(5, 8),
  );
});

it("rejects missing, nonfinite, calm and out-of-domain samples", () => {
  for (const field of [
    uniform(0, 0),
    uniform(-99, 0),
    uniform(NaN, 100),
    uniform(0, Infinity),
    { ...g, uvCms: g.uvCms.slice(1) },
  ]) {
    expect(direction(field, p)).toBeUndefined();
    expect(advance(field, p, 300)).toBeUndefined();
  }
  for (const lon of [NaN, -117.001, -115.999])
    expect(direction(g, { ...p, lon })).toBeUndefined();
});

const north = uniform(0, 500);
const flat = (q: typeof p) => ({
  x: 200,
  y: 300 - ((q.lat - p.lat) * 111195) / 100,
});
const seed = () => vi.fn<() => typeof p | undefined>().mockReturnValueOnce(p);

it("projects station lean downwind as the camera turns and drops hidden tips", () => {
  const origin = flat(p);
  const turn = (q: typeof p) => ({
    x: origin.x + origin.y - flat(q).y,
    y: origin.y,
  });
  expect(stationLean(north, p, origin, 500, flat)).toEqual({
    x: 0,
    y: -1,
    speed: 5,
  });
  expect(stationLean(north, p, origin, 500, turn)).toEqual({
    x: 1,
    y: 0,
    speed: 5,
  });
  expect(stationLean(uniform(0, -400), p, origin, 500, turn)).toEqual({
    x: -1,
    y: 0,
    speed: 4,
  });
  expect(stationLean(north, p, origin, 500, () => undefined)).toBeUndefined();
  expect(stationLean(north, p, origin, 500, () => origin)).toBeUndefined();
  const project = vi.fn(turn);
  expect(stationLean(uniform(0, 20), p, origin, 500, project)).toBeUndefined();
  expect(
    stationLean(north, { ...p, lat: 34 }, origin, 500, project),
  ).toBeUndefined();
  expect(project).not.toHaveBeenCalled();
});

it("uses bounded midpoint steps with conservative local corner rounding", () => {
  const [line] = streamlines(north, 1000, 600, 100, seed(), flat);
  const spacing = 65 * 1.12;
  const step = spacing / 7;
  expect(line?.samples[1]?.y).toBeCloseTo(300 - step);
  expect(line?.samples.length).toBe(13);
  expect(line?.speed).toBeCloseTo(5);
  expect(line?.path).toMatch(
    /^M200.0 300.0L200.0 291.6Q200.0 289.6 200.0 287.6/,
  );
  const [bounded] = streamlines(north, 1000, 600, 1000, seed(), (q) => ({
    x: 100,
    y: 200 - ((q.lat - p.lat) * 111195) / 1000,
  }));
  expect(bounded?.samples).toHaveLength(25);
  expect(bounded?.samples.at(-1)?.y).toBeCloseTo(200 - 24 * 1.6);
});

it("stops before calm midpoints and invalid field edges", () => {
  const step = (65 * 1.12 * 100) / 7 / 111195;
  const reversing = {
    ...north,
    step,
    west: p.lon,
    south: p.lat,
    uvCms: [0, 500, 0, 500, 0, -500, 0, -500],
  };
  for (const field of [
    reversing,
    // Each sample exceeds 1 m/s but a zero lies between sample positions.
    { ...reversing, uvCms: [0, 600, 0, 600, 0, -200, 0, -200] },
    { ...reversing, uvCms: [0, 200, 0, 200, 0, -600, 0, -600] },
    { ...north, south: p.lat - 1 + step * 0.75 },
  ]) {
    const project = vi.fn(flat);
    expect(streamlines(field, 1000, 600, 100, seed(), project)).toEqual([]);
    expect(project).toHaveBeenCalledOnce();
  }
});

it("scales pulse time by projected length with bounded relative velocity", () => {
  const speeds = [0, 1, 3, 6, 9, 12, 20].map(visualVelocity);
  expect(speeds[0]).toBe(25);
  expect(speeds.at(-1)).toBe(115);
  for (let i = 1; i < 6; i++)
    expect(speeds[i]).toBeGreaterThan(speeds[i - 1] ?? 0);
  const lines = streamlines(north, 1000, 600, 100, seed(), flat);
  const [full] = movingStreams(lines, 1000, 600, (q) => q);
  const [orbit] = movingStreams(lines, 1000, 600, (q) => ({
    ...q,
    y: q.y * 0.96,
  }));
  const [half] = movingStreams(lines, 1000, 600, (q) => ({ ...q, y: q.y / 2 }));
  expect(full?.duration).toBeCloseTo(124.8 / visualVelocity(5));
  expect(orbit?.path).not.toBe(full?.path);
  expect(orbit?.duration).toBe(full?.duration);
  expect(half?.duration).toBeCloseTo(62.4 / visualVelocity(5));
  const fast = streamlines(uniform(0, 1600), 1000, 600, 100, seed(), flat);
  const [short] = movingStreams(fast, 1000, 600, (q) => ({ ...q, y: q.y / 5 }));
  expect(fast[0]?.duration).toBeCloseTo(124.8 / 115);
  expect(short?.duration).toBe(0.9);
});

it("keeps short mobile pulses ordered even at the minimum cycle time", () => {
  let previous = Infinity;
  for (const speed of [200, 500, 900, 1600]) {
    const [line] = streamlines(
      uniform(0, speed),
      375,
      600,
      1000,
      seed(),
      (q) => ({ x: 100, y: 200 - ((q.lat - p.lat) * 111195) / 1600 }),
    );
    if (!line) throw Error("Missing short line");
    expect(line.samples).toHaveLength(25);
    expect(line.duration).toBeGreaterThanOrEqual(0.9);
    expect(line.duration).toBeLessThanOrEqual(1.15);
    expect(line.duration).toBeLessThan(previous);
    previous = line.duration;
  }
});

it("reprojects half the stable seeds without resampling the field", () => {
  const ground = vi.fn((x: number, y: number) => ({
    lon: p.lon + x / 3000,
    lat: p.lat - y / 3000,
  }));
  const build = () =>
    streamlines(north, 1000, 600, 100, ground, (q) => ({
      x: (q.lon - p.lon) * 3000,
      y: 150 + (p.lat - q.lat) * 800,
    }));
  const lines = build();
  expect(ground).toHaveBeenCalledTimes(112);
  expect(lines).toEqual(build());
  expect(lines.length).toBeGreaterThan(10);
  const preview = movingStreams(lines, 1000, 600, ({ x, y }) => ({
    x: 1000 - x,
    y,
  }));
  expect(preview.map((l) => l.id)).toEqual(
    lines.filter((_, i) => i % 2 === 0).map((l) => l.id),
  );
  expect(preview[0]?.path).toMatch(/^M9\d\d/);
  expect(streamlines(north, 1000, 600, 100, () => p, flat)).toHaveLength(1);
});

it("terminates at the first invalid, occluded or discontinuous projection", () => {
  for (const gap of [
    undefined,
    { x: NaN, y: 100 },
    { x: 900, y: 100 },
    { x: -1, y: 100 },
  ]) {
    const project = vi.fn((q: typeof p) => {
      const s = flat(q);
      return Math.abs(s.y - 268.8) < 0.01 ? gap : s;
    });
    const [line] = streamlines(north, 1000, 600, 100, seed(), project);
    expect(project).toHaveBeenCalledTimes(4);
    expect(line?.samples).toHaveLength(3);
    expect(line?.path).toMatch(/L200.0 279.2$/);
    const full = streamlines(north, 1000, 600, 100, seed(), flat);
    const [moving] = movingStreams(full, 1000, 600, (q) =>
      Math.abs(q.y - 268.8) < 0.01 ? gap : q,
    );
    expect(moving?.path).toBe(line?.path);
  }
});
