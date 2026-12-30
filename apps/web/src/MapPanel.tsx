import { useEffect, useRef, useState } from "react";
import type { Point } from "./ranking";
import { StationMarks, type Frame } from "./StationMarks";
export type Surface = "locator" | "map" | "scene";
type Props = {
  points: Point[];
  boundary: number[][];
  choose: (id: string) => void;
  selected: string;
  surface: Surface;
  haze: boolean;
  wind?: import("./wind").Wind;
  focus?: { id: string };
  sceneReady?: (signal: AbortSignal) => void;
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
  return props.surface === "locator" ? (
    <Locator {...props} />
  ) : (
    <Arc key={props.surface} {...props} />
  );
}
function Arc(props: Props) {
  const host = useRef<HTMLDivElement>(null);
  const [session, setSession] = useState<Session>();
  const [frame, project] = useState<Frame>();
  const current = useRef(props);
  const focused = useRef(props.focus);
  useEffect(() => {
    if (!session || !props.wind) return;
    session.setWind(props.wind);
    return () => session.setWind(undefined);
  }, [session, props.wind]);
  useEffect(() => {
    current.current = props;
    if (!session) return;
    session.update(props.points, props.selected);
    if (props.focus && props.focus !== focused.current) {
      focused.current = props.focus;
      if (props.focus.id === props.selected) session.focus(props.selected);
    }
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
    // StrictMode can dispose the first mount before the request starts.
    void Promise.resolve()
      .then(() => {
        signal.throwIfAborted();
        return basemapKey(signal);
      })
      .then(async (key) => {
        signal.throwIfAborted();
        if (!key) return fail();
        const sdk = await import("./arc");
        signal.throwIfAborted();
        const live = await sdk.mount(
          host.current!,
          current.current.points,
          (id) => {
            if (!signal.aborted) current.current.choose(id);
          },
          signal,
          fail,
          key,
          current.current.surface === "scene",
          (frame) => {
            if (!signal.aborted) project(frame);
          },
        );
        clearTimeout(timer);
        if (signal.aborted) return;
        setSession(live);
        if (current.current.surface === "scene")
          current.current.sceneReady?.(signal);
      })
      .catch(fail);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, []);
  return (
    <div className="canvas">
      <div ref={host} className="arcHost" inert={!session} />
      {session && frame && (
        <svg
          className="overlay"
          data-moving={frame.moving}
          role="group"
          aria-label="Monitoring stations"
        >
          {props.wind && frame.streams && (
            <g
              className="windFlow"
              aria-hidden="true"
              pointerEvents="none"
              fill="none"
            >
              <defs>
                <marker
                  id="flowTip"
                  markerWidth="7"
                  markerHeight="7"
                  refX="5"
                  refY="3"
                  orient="auto"
                  markerUnits="userSpaceOnUse"
                >
                  <path d="M0 0L6 3L0 6L1.7 3Z" fill="#245c78" />
                </marker>
              </defs>
              {frame.streams.map(({ id, path, duration }) => {
                // A stable phase per seed keeps surviving paths out of sync.
                const phase = (id * 0.618) % 1;
                const timing = (lag: number) => ({
                  animationDuration: duration + "s",
                  animationDelay: -(1 + phase - lag) * duration + "s",
                });
                return (
                  <g key={id}>
                    <path
                      d={path}
                      stroke="white"
                      strokeWidth="3"
                      opacity=".48"
                    />
                    <path
                      d={path}
                      className="windBase"
                      stroke="#397fa3"
                      strokeWidth="1.25"
                      markerEnd="url(#flowTip)"
                      opacity=".52"
                    />
                    <path
                      d={path}
                      pathLength="100"
                      className="windPulse"
                      stroke="#8ccde3"
                      strokeWidth="1.65"
                      opacity=".8"
                      strokeDasharray="19 81"
                      style={timing(0.17)}
                    />
                    <path
                      d={path}
                      pathLength="100"
                      className="windPulse"
                      stroke="#126f9b"
                      strokeWidth="2.25"
                      opacity=".92"
                      strokeDasharray="12 88"
                      style={timing(0)}
                    />
                  </g>
                );
              })}
            </g>
          )}
          <StationMarks {...props} frame={frame} />
        </svg>
      )}
      {props.wind && frame?.streams?.length === 0 && (
        <span className="windEmpty" role="status">
          No wind lines here · Try Reset extent
        </span>
      )}
      {!session ? (
        <>
          <div className="mapPreview" inert aria-hidden="true">
            <Locator {...props} surface="locator" />
          </div>
          <div className="notice" role="status">
            {props.surface === "scene"
              ? "Loading 3D terrain…"
              : "Loading 2D map…"}
          </div>
        </>
      ) : (
        <div className="tools arcTools">
          <button aria-label="Zoom out" onClick={() => session.zoom(-1)}>
            −
          </button>
          <button aria-label="Zoom in" onClick={() => session.zoom(1)}>
            +
          </button>
          <button onClick={session.reset}>Reset extent</button>
          {props.surface === "scene" && (
            <button aria-label="Reset north" onClick={session.north}>
              ↑ N
            </button>
          )}
        </div>
      )}
    </div>
  );
}
const clamp = (x: number, min: number, max: number) =>
  Math.min(max, Math.max(min, x));
function Locator(props: Props) {
  const { points, selected, boundary } = props;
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
  const pins = points.map(({ site }) => ({
    aqs: site.aqs,
    x: x(+site.lon),
    y: y(+site.lat),
  }));
  function move(x: number, y: number) {
    pan([
      clamp(x, (-w * (zoom - 1)) / 2, (w * (zoom - 1)) / 2),
      clamp(y, (-h * (zoom - 1)) / 2, (h * (zoom - 1)) / 2),
    ]);
  }
  function change(next: number, id = selected) {
    const p = pins.find((p) => p.aqs === id)!;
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
        <text x={w - 70} y="23" textAnchor="middle">
          N
        </text>
        <path d={"M" + (w - 70) + " 27l-6 14 6-3 6 3Z"} fill="#456e63" />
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
        <StationMarks {...props} frame={{ w, h, positions: pins }} />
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
