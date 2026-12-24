import { useEffect, useRef, useState } from "react";
import type { Point } from "./ranking";
type Props = {
  points: Point[];
  boundary: number[][];
  choose: (id: string) => void;
  selected: string;
  explore: boolean;
  fail: () => void;
};
type Session = Awaited<ReturnType<typeof import("./arc").mount>>;

async function basemapKey(signal: AbortSignal) {
  if (import.meta.env.MODE !== "public") {
    const key = import.meta.env.VITE_ARCGIS_API_KEY?.trim();
    return key?.startsWith("YOUR_") ? undefined : key;
  }
  const res = await fetch("/runtime.json", {
    signal: AbortSignal.any([signal, AbortSignal.timeout(5000)]),
    mode: "same-origin",
    redirect: "error",
    cache: "no-store",
    credentials: "omit",
  });
  if (
    res.status !== 200 ||
    res.headers.get("content-type")?.split(";")[0] !== "application/json"
  )
    return;
  const data: unknown = await res.json();
  if (
    data &&
    typeof data === "object" &&
    Object.keys(data).length === 1 &&
    "arcgisApiKey" in data &&
    typeof data.arcgisApiKey === "string" &&
    /^[A-Za-z0-9._~-]{32,4096}$/.test(data.arcgisApiKey) &&
    !data.arcgisApiKey.startsWith("YOUR_")
  )
    return data.arcgisApiKey;
}

export function MapPanel(props: Props) {
  return props.explore ? <Arc {...props} /> : <Locator {...props} />;
}
function Arc(props: Props) {
  const host = useRef<HTMLDivElement>(null);
  const [session, setSession] = useState<Session>();
  const current = useRef(props);
  useEffect(() => {
    current.current = props;
    session?.update(props.points, props.selected);
  }, [props, session]);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    function fail() {
      if (!signal.aborted) {
        controller.abort();
        current.current.fail();
      }
    }
    const timer = setTimeout(fail, 30000);
    void basemapKey(signal)
      .then(async (key) => {
        signal.throwIfAborted();
        if (!key) return fail();
        const sdk = await import("./arc");
        signal.throwIfAborted();
        const live = await sdk.mount(
          host.current!,
          current.current.points,
          (id) => current.current.choose(id),
          signal,
          fail,
          key,
        );
        clearTimeout(timer);
        if (!signal.aborted) setSession(live);
      })
      .catch(fail);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, []);
  return (
    <div className="canvas">
      <div ref={host} className="arcHost" />
      {!session ? (
        <div className="notice">Opening ArcGIS…</div>
      ) : (
        <div className="tools arcTools">
          <button aria-label="Zoom out" onClick={() => session.zoom(-1)}>
            −
          </button>
          <button aria-label="Zoom in" onClick={() => session.zoom(1)}>
            +
          </button>
          <button onClick={session.reset}>Reset extent</button>
        </div>
      )}
    </div>
  );
}
const clamp = (x: number, min: number, max: number) =>
  Math.min(max, Math.max(min, x));
function Locator({ points, selected, choose, boundary }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const [[w, h], resize] = useState([800, 420] as [number, number]);
  const [full, toggle] = useState(false);
  const [zoom, scale] = useState(1);
  const [[dx, dy], pan] = useState<[number, number]>([0, 0]);
  const drag = useRef<number[]>([]);
  useEffect(() => {
    const node = host.current!;
    const observer = new ResizeObserver(() =>
      resize([node.clientWidth, node.clientHeight]),
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  const compact = w < 580;
  const positions = points.map(({ site }) => [+site.lon, +site.lat]);
  const area = full ? boundary : positions;
  const xs = area.map((p) => p[0]!),
    ys = area.map((p) => p[1]!);
  const left = Math.min(...xs),
    right = Math.max(...xs),
    low = Math.min(...ys),
    high = Math.max(...ys);
  const ratio = Math.cos(((low + high) * Math.PI) / 360);
  const k =
    zoom *
    Math.min(
      (w * (full ? 0.92 : 0.64)) / Math.max(0.01, (right - left) * ratio),
      (h * 0.42) / Math.max(0.01, high - low),
    );
  const x = (lon: number) =>
    w / 2 + dx + (lon - (left + right) / 2) * ratio * k;
  const y = (lat: number) => h * 0.46 + dy - (lat - (high + low) / 2) * k;
  const pins = points
    .map((p) => ({ ...p, x: x(+p.site.lon), y: y(+p.site.lat) }))
    .sort((a, b) => a.x - b.x);
  const labels: { x: number; y: number; width: number }[] = [];
  function badge(pin: (typeof pins)[number], i: number) {
    const text = (compact ? "" : pin.site.name + " ") + (pin.token ?? "—");
    const width = compact ? 55 : text.length * 7 + 28;
    const east = i % 2 === 1;
    const down = pin.y > h * 0.46;
    let best = Infinity,
      bx = 0,
      by = 0;
    for (let cy = 23; cy < h - 48; cy += 6) {
      for (let cx = width / 2 + 7; cx <= w - width / 2 - 6; cx += 5) {
        const overlap = labels.some(
          (l) =>
            Math.abs(cx - l.x) < (width + l.width) / 2 + 5 &&
            Math.abs(cy - l.y) < 35,
        );
        const covers = pins.some(
          (p) => Math.abs(cx - p.x) < width / 2 + 10 && Math.abs(cy - p.y) < 28,
        );
        const cost =
          (overlap ? 1e6 : 0) +
          (covers ? 1e5 : 0) +
          Math.hypot(
            cx - pin.x - (east ? 1 : -1) * width * 0.29,
            cy - pin.y - (down ? 1 : -1) * h * 0.17,
          );
        if (cost < best) {
          best = cost;
          bx = cx;
          by = cy;
        }
      }
    }
    labels.push({ x: bx, y: by, width });
    return { ...pin, bx, by, text, width };
  }
  const visible = pins
    .filter((p) => p.x >= 0 && p.x <= w && p.y >= 0 && p.y <= h)
    .map(badge);
  function move(x: number, y: number) {
    pan([
      clamp(x, (-w * (zoom - 1)) / 2, (w * (zoom - 1)) / 2),
      clamp(y, (-h * (zoom - 1)) / 2, (h * (zoom - 1)) / 2),
    ]);
  }
  function change(next: number, id = selected) {
    const p = pins.find((p) => p.site.aqs === id)!;
    scale(next);
    pan([
      (-(p.x - dx - w / 2) / zoom) * (next - 1),
      (-(p.y - dy - h * 0.46) / zoom) * (next - 1),
    ]);
  }
  useEffect(() => {
    if (zoom > 1) change(zoom, selected);
  }, [selected]);
  return (
    <div ref={host} className="canvas">
      <svg
        aria-label="Local station locator, north up"
        role="group"
        width="100%"
        height="100%"
        style={{ touchAction: zoom > 1 ? "none" : "pan-y" }}
        onPointerDown={(e) => {
          if (zoom > 1 && !(e.target as Element).closest("[data-pin]")) {
            drag.current = [e.clientX - dx, e.clientY - dy];
            e.currentTarget.setPointerCapture(e.pointerId);
          }
        }}
        onPointerMove={(e) => {
          if (e.currentTarget.hasPointerCapture(e.pointerId))
            move(e.clientX - drag.current[0]!, e.clientY - drag.current[1]!);
        }}
      >
        <polygon
          fill="#faf6e9"
          stroke="#779d92"
          strokeWidth="1.6"
          points={boundary.map((p) => x(p[0]!) + "," + y(p[1]!)).join(" ")}
        />
        <text x={w - 24} y="24" textAnchor="middle">
          N
        </text>
        <path d={"M" + (w - 24) + " 29l-6 14 6-3 6 3Z"} fill="#456e63" />
        {!compact && zoom === 1 && (
          <text
            x={w * 0.42}
            y={h * 0.64}
            textAnchor="middle"
            className="county"
          >
            RIVERSIDE COUNTY
          </text>
        )}
        {visible.map((p) => (
          <line
            key={p.site.aqs}
            x1={p.x}
            y1={p.y}
            x2={p.bx}
            y2={p.by}
            stroke={p.color}
            strokeWidth={1.3}
          />
        ))}
        {visible.map((p) => {
          const active = p.site.aqs === selected;
          return (
            <g
              key={p.site.aqs}
              data-pin=""
              role="button"
              tabIndex={0}
              aria-label={p.site.name + ", " + (p.token ?? "unreported")}
              aria-pressed={active}
              onClick={() => choose(p.site.aqs)}
              onKeyDown={(e) => {
                if (["Enter", " "].includes(e.key)) {
                  e.preventDefault();
                  choose(p.site.aqs);
                }
              }}
            >
              {active && (
                <circle
                  cx={p.x}
                  cy={p.y}
                  r={compact ? 10 : 16}
                  fill="none"
                  stroke="#076453"
                  strokeWidth="2.5"
                />
              )}
              <circle
                cx={p.x}
                cy={p.y}
                r={compact ? 5 : 9}
                fill={p.token === null ? "white" : p.color}
                stroke={p.token === null ? p.color : "white"}
                strokeWidth="2"
              />
              <rect
                className="badge"
                x={p.bx - p.width / 2}
                y={p.by - 15}
                rx="7"
                width={p.width}
                height="30"
                fill={active ? "#143832" : "white"}
              />
              <circle
                cx={p.bx - p.width / 2 + 10}
                cy={p.by}
                r="4"
                fill={p.token === null ? "none" : p.color}
                stroke={active ? "white" : p.color}
              />
              <text
                x={p.bx + 6}
                y={p.by + 4.5}
                textAnchor="middle"
                fill={active ? "white" : "#143832"}
              >
                {p.text}
              </text>
            </g>
          );
        })}
      </svg>
      <div
        className="tools"
        onKeyDown={(e) => {
          const step = 32;
          if (e.key.startsWith("Arrow")) {
            e.preventDefault();
            move(
              dx +
                (e.key === "ArrowRight"
                  ? -step
                  : e.key === "ArrowLeft"
                    ? step
                    : 0),
              dy +
                (e.key === "ArrowDown"
                  ? -step
                  : e.key === "ArrowUp"
                    ? step
                    : 0),
            );
          }
        }}
      >
        <button
          disabled={zoom === 1}
          aria-label="Zoom out"
          onClick={() => change(zoom - 1)}
        >
          −
        </button>
        <button
          disabled={zoom === 4}
          aria-label="Zoom in"
          onClick={() => change(zoom + 1)}
        >
          +
        </button>
        {zoom > 1 ? (
          <button title="Arrow keys pan" onClick={() => change(1)}>
            Reset extent
          </button>
        ) : (
          <button onClick={() => toggle(!full)}>
            {full ? "Station view" : "Full county"}
          </button>
        )}
      </div>
      <span className="credit">Local locator · Census 2023</span>
    </div>
  );
}
