// One SHA-256 pinned HRRR analysis. Grid rows run south to north.
const sha = "e1132575c945d30d54c4fb6a786c86893173abf078767d688bae1a25b6b416ea";
export type Wind = {
  west: number;
  south: number;
  step: number;
  width: number;
  height: number;
  uvCms: number[];
};
export async function loadWind(signal: AbortSignal): Promise<Wind> {
  const res = await fetch("/assets/ceii-wind-20231030T15Z.json", {
    signal: AbortSignal.any([signal, AbortSignal.timeout(9000)]),
    mode: "same-origin",
    credentials: "omit",
    redirect: "error",
  });
  if (!res.ok) throw Error("Wind unavailable");
  const bytes = await res.arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  if (
    Array.from(digest, (b) => b.toString(16).padStart(2, "0")).join("") !== sha
  )
    throw Error("Wind version mismatch");
  return JSON.parse(new TextDecoder().decode(bytes));
}

type XY = { x: number; y: number };
type Geo = { lon: number; lat: number };
// Return the direction of motion, not the meteorological direction of origin.
export function direction(g: Wind, { lon, lat }: Geo) {
  const x = (lon - g.west) / g.step,
    y = (lat - g.south) / g.step;
  if (!(x >= 0 && x <= g.width - 1 && y >= 0 && y <= g.height - 1)) return;
  const i = Math.min(Math.floor(x), g.width - 2),
    j = Math.min(Math.floor(y), g.height - 2);
  const dx = x - i,
    dy = y - j;
  const row = (n: number) => {
    const a = g.uvCms[n],
      b = g.uvCms[n + 2];
    return a == null || b == null ? NaN : a * (1 - dx) + b * dx;
  };
  const component = (k: number) => {
    const n = (j * g.width + i) * 2 + k;
    return (row(n) * (1 - dy) + row(n + 2 * g.width) * dy) / 100;
  };
  const u = component(0),
    v = component(1),
    speed = Math.hypot(u, v);
  if (!Number.isFinite(speed) || speed < 1) return;
  return { east: u / speed, north: v / speed, speed };
}

export function advance(g: Wind, p: Geo, meters: number, d = direction(g, p)) {
  if (!d) return;
  return {
    lon:
      p.lon + (meters * d.east) / (111195 * Math.cos((p.lat * Math.PI) / 180)),
    lat: p.lat + (meters * d.north) / 111195,
  };
}

// Use the same terrain projection as the station. Only the local tangent
// determines the screen direction, independent of the symbol's pixel size.
export function stationLean(
  field: Wind,
  site: Geo,
  screen: XY,
  meters: number,
  project: (p: Geo) => XY | undefined,
) {
  const flow = direction(field, site);
  if (!flow) return;
  const tip = advance(field, site, meters, flow);
  if (!tip || !direction(field, tip)) return;
  const q = project(tip);
  if (!q) return;
  const dx = q.x - screen.x;
  const dy = q.y - screen.y;
  const length = Math.hypot(dx, dy);
  if (Number.isFinite(length) && length > 1)
    return { x: dx / length, y: dy / length, speed: flow.speed };
}

const MIN_VELOCITY = 25;
const MAX_VELOCITY = 115;

// CSS pixels per second, independent of map scale and terrain exaggeration.
export function visualVelocity(speed: number) {
  return Math.min(MAX_VELOCITY, Math.max(MIN_VELOCITY, 17 + 8.2 * speed));
}

export type Stream = { id: number; path: string; duration: number };
export type Track<T> = Stream & { samples: T[]; speed: number; maxGap: number };

const MAX_STEPS = 24;
const MAX_STEP_METERS = 1600;
const MIN_LENGTH = 13;
const OVERLAP_CELL_PX = 12;
const SEED_SPACING_FACTOR = 1.12;
const CORNER_INSET_PX = 2;
const distance = (a: XY, b: XY) => Math.hypot(a.x - b.x, a.y - b.y);
const coords = (p: XY) => p.x.toFixed(1) + " " + p.y.toFixed(1);

function visible(p: XY | undefined, w: number, h: number): p is XY {
  return !!p && p.x >= 0 && p.x <= w && p.y >= 0 && p.y <= h - 34;
}

// Round only the immediate corner of each continuous, visibility-checked run.
function stroke(samples: XY[], speed: number, length: number) {
  const inset = (a: XY, b: XY) => {
    const t = Math.min(0.25, CORNER_INSET_PX / distance(a, b));
    return coords({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
  };
  let path = "";
  for (const [i, point] of samples.entries()) {
    const prev = samples[i - 1],
      next = samples[i + 1];
    if (!prev) path = "M" + coords(point);
    else if (!next) path += "L" + coords(point);
    else
      path +=
        "L" +
        inset(point, prev) +
        "Q" +
        coords(point) +
        " " +
        inset(point, next);
  }
  // Short runs (especially on phones) still distinguish stronger winds
  // without flashing. The minimum cycle falls from 1.15 to 0.9 seconds.
  const velocity = visualVelocity(speed);
  const slowFraction =
    (MAX_VELOCITY - velocity) / (MAX_VELOCITY - MIN_VELOCITY);
  return {
    path,
    duration: Math.max(0.9 + 0.25 * slowFraction, length / velocity),
  };
}

// Keep the scene's projected samples (including terrain anchors) only for
// successful paths. Seed IDs and animation phases survive visibility changes.
export function streamlines<T extends XY>(
  g: Wind,
  w: number,
  h: number,
  metersPerPixel: number,
  ground: (x: number, y: number) => Geo | undefined,
  project: (p: Geo) => T | undefined,
) {
  const lines: Track<T>[] = [];
  const occupied = new Set<string>();
  const cell = ({ x, y }: XY) =>
    Math.floor(x / OVERLAP_CELL_PX) + "," + Math.floor(y / OVERLAP_CELL_PX);
  const mobile = w < 600;
  const spacing =
    SEED_SPACING_FACTOR * Math.max(mobile ? 52 : 65, Math.sqrt((w * h) / 170));
  const maxLength = spacing * (mobile ? 1.45 : 1.75);
  const maxGap = spacing * 0.5;
  const step = Math.min(
    MAX_STEP_METERS,
    Math.max(1, (metersPerPixel * spacing) / 7),
  );
  let id = 0;
  for (let y = spacing / 2; y < h - 36; y += spacing) {
    for (let x = spacing / 2; x < w; x += spacing) {
      id++;
      const seed = ground(
        x + Math.sin(y) * spacing * 0.25,
        y + Math.cos(x) * spacing * 0.18,
      );
      if (!seed) continue;
      let p: Geo = seed;
      let d = direction(g, p);
      if (!d) continue;
      let last = project(p);
      if (!visible(last, w, h)) continue;
      if (occupied.has(cell(last))) continue;
      const samples: T[] = [last];
      let length = 0,
        totalSpeed = 0;
      for (let n = 0; n < MAX_STEPS; n++) {
        const mid = advance(g, p, step / 2, d);
        const flow = mid && direction(g, mid);
        // A reversal within half a step can hide a calm crossing between
        // samples. Stop before drawing a hairpin through it.
        if (!flow || flow.east * d.east + flow.north * d.north <= 0) break;
        // Take the full step from the original point in the midpoint direction.
        const next = advance(g, p, step, flow);
        if (!next) break;
        d = direction(g, next);
        if (!d || flow.east * d.east + flow.north * d.north <= 0) break;
        const q = project(next);
        if (!visible(q, w, h)) break;
        const dist = distance(q, last);
        if (dist > maxGap || length + dist > maxLength) break;
        length += dist;
        totalSpeed += flow.speed;
        samples.push(q);
        p = next;
        last = q;
      }
      if (length > MIN_LENGTH) {
        // Thin converging runs without cutting a continuous line into fragments.
        const cells = samples.map(cell);
        if (cells.filter((key) => occupied.has(key)).length > cells.length / 3)
          continue;
        for (const key of cells) occupied.add(key);
        const speed = totalSpeed / (samples.length - 1);
        lines.push({
          id,
          samples,
          speed,
          maxGap,
          ...stroke(samples, speed, length),
        });
      }
    }
  }
  return lines;
}

// During navigation keep every other visible track. Never join across a gap.
export function movingStreams<T>(
  tracks: Track<T>[],
  w: number,
  h: number,
  project: (sample: T) => XY | undefined,
) {
  const lines: Stream[] = [];
  for (const [i, track] of tracks.entries()) {
    if (i % 2) continue;
    const points: XY[] = [];
    let length = 0;
    for (const sample of track.samples) {
      const q = project(sample);
      if (!visible(q, w, h)) break;
      const last = points.at(-1);
      const dist = last ? distance(last, q) : 0;
      if (dist > track.maxGap) break;
      length += dist;
      points.push(q);
    }
    if (length <= MIN_LENGTH) continue;
    const line = stroke(points, track.speed, length);
    // Changing CSS duration also retimes all elapsed cycles. Keep the last
    // settled timing through small perspective changes during a slow orbit.
    if (Math.abs(line.duration - track.duration) < track.duration * 0.1)
      line.duration = track.duration;
    lines.push({ id: track.id, ...line });
  }
  return lines;
}
