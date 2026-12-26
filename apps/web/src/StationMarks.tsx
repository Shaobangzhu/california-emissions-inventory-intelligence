import type { Point } from "./ranking";
import type { Stream } from "./wind";

export type Frame = {
  w: number;
  h: number;
  streams?: Stream[];
  moving?: boolean;
  positions: {
    x: number;
    y: number;
    aqs: string;
    lean?: { x: number; y: number; speed: number };
  }[];
};

type Pin = Point & Frame["positions"][number];
type Label = { bx: number; by: number; width: number };

const HAZE_WIDTH = 1.2;
const HAZE_HEIGHT = 1.3;
const HAZE_CORE_PX = 64;
const MAX_LEAN_PX = 17;

function sceneHazeScale(pin: Pin, pins: Pin[], scale: number) {
  // Narrow the soft cores of neighboring readings before they blend together.
  let width = HAZE_WIDTH * scale;
  let nearest = Infinity;
  for (const other of pins) {
    if (other === pin || other.relative === null) continue;
    const gap = Math.hypot(other.x - pin.x, other.y - pin.y);
    nearest = Math.min(nearest, gap);
    width = Math.min(width, Math.max(0.3, gap / HAZE_CORE_PX));
  }
  const height = Math.min(HAZE_HEIGHT * scale, 2 * width);
  const limit = Math.min(MAX_LEAN_PX * scale, nearest * 0.2);
  return { width, height, limit };
}

// Try a small set of screen-space offsets. Keep the anchors at the monitors,
// even when nearby stations need labels on opposite sides.
function place(
  pins: Pin[],
  w: number,
  bottom: number,
  compact: boolean,
  scene: boolean,
) {
  const height = compact ? 42 : 32;
  const labels: Label[] = [];
  const center = (56 + bottom) / 2;
  // On phones, reserve three separate columns above and below the cluster.
  // Align each row west to east so leaders for adjacent monitors stay apart.
  const splitRows =
    compact &&
    pins.length === 6 &&
    pins.every(({ y }) => y > 110 && y < bottom - 54);
  const upper = [...pins].sort((a, b) => a.y - b.y).slice(0, 3);
  const rows = [
    pins.filter((p) => upper.includes(p)),
    pins.filter((p) => !upper.includes(p)),
  ];
  return pins.map((pin, i) => {
    const value = pin.token ?? "Unreported";
    const width = compact
      ? Math.min(106, Math.floor((w - 24) / 3))
      : (pin.site.name.length + value.length) * 7 + 42;
    if (splitRows) {
      const above = upper.includes(pin);
      const row = rows[above ? 0 : 1]!;
      const bx = (w * (row.indexOf(pin) + 0.5)) / 3;
      const by = above
        ? Math.max(56 + height / 2, Math.min(...row.map((p) => p.y)) - 64)
        : Math.min(bottom - height / 2, Math.max(...row.map((p) => p.y)) + 54);
      return { ...pin, width, height, bx, by, value };
    }
    // A distant station can sort between two neighbors after projection.
    const neighbor =
      scene &&
      pins.find(
        (p) =>
          p !== pin &&
          Math.abs(p.x - pin.x) < width &&
          Math.abs(p.y - pin.y) < height,
      );
    const right = neighbor ? pin.x > neighbor.x : i % 2;
    const dx = (right ? 1 : -1) * width * (neighbor ? 0.4 : 0.32);
    const dy = (pin.y > center ? 1 : -1) * (compact ? 52 : 68);
    let best = Infinity;
    let label = { bx: 0, by: 0, width };
    for (const row of [1, -1, 0, 2, -2, 3, -3]) {
      for (const col of [1, -1, 0, 2, -2, 3, -3, 4, -4]) {
        const bx = Math.max(
          width / 2 + 6,
          Math.min(w - width / 2 - 6, pin.x + dx * col),
        );
        const by = Math.max(
          56 + height / 2,
          Math.min(bottom - height / 2, pin.y + dy * row),
        );
        const overlap = labels.some(
          (l) =>
            Math.abs(bx - l.bx) < (width + l.width) / 2 + 5 &&
            Math.abs(by - l.by) < height + 5,
        );
        const covers = pins.some(
          (p) =>
            Math.abs(bx - p.x) < width / 2 + 15 &&
            Math.abs(by - p.y) < height / 2 + 15,
        );
        const cost =
          (overlap ? 1e6 : 0) +
          (covers ? 1e5 : 0) +
          Math.hypot(bx - pin.x - dx, by - pin.y - dy);
        if (cost < best) {
          best = cost;
          label = { bx, by, width };
        }
      }
    }
    labels.push(label);
    return { ...pin, ...label, height, value };
  });
}

export function StationMarks({
  points,
  selected,
  choose,
  haze,
  frame,
  surface,
}: {
  points: Point[];
  selected: string;
  choose: (aqs: string) => void;
  haze: boolean;
  frame: Frame;
  surface: "locator" | "map" | "scene";
}) {
  const { w, h, positions } = frame;
  const compact = w < 580;
  const locator = surface === "locator";
  const scene = surface === "scene";
  const scale = compact ? 0.68 : 1;
  const pins = positions
    .filter(
      ({ x, y }) => x >= 0 && x <= w && y >= 0 && y <= h - (locator ? 0 : 32),
    )
    .map(({ x, y, aqs, lean }) => ({
      lean,
      aqs,
      ...points.find((p) => p.site.aqs === aqs)!,
      x,
      y,
    }))
    .sort((a, b) => a.x - b.x);
  const visible = place(pins, w, h - (locator ? 56 : 86), compact, scene);
  return (
    <>
      {haze &&
        visible.map((pin) => {
          const { site, x, y, relative, color } = pin;
          if (relative === null) return null;
          const id = "haze-" + site.aqs;
          const size = scene ? sceneHazeScale(pin, visible, scale) : undefined;
          // Undo the nonuniform SVG scale so the offset follows the projected
          // direction in CSS pixels. The rotated wisp keeps its own local axes.
          function shift(fraction: number) {
            const { lean } = pin;
            if (!size || !lean) return;
            const strength = Math.min(1, 0.65 + 0.035 * lean.speed);
            const px = size.limit * strength * fraction;
            return {
              transform: `translate(${(lean.x * px) / size.width}px, ${(lean.y * px) / size.height}px)`,
            };
          }
          return (
            <g
              key={id}
              className="stationHaze"
              aria-hidden="true"
              pointerEvents="none"
              opacity={scene ? 0.46 + 0.26 * relative : 0.34 + 0.36 * relative}
              transform={`translate(${x} ${y}) scale(${size ? size.width + " " + size.height : scale})`}
              fill={`url(#${id})`}
            >
              <radialGradient id={id} fx="43%" fy="58%">
                <stop stopColor={color} />
                <stop offset="0.42" stopColor={color} stopOpacity="0.58" />
                <stop offset="0.76" stopColor={color} stopOpacity="0.14" />
                <stop offset="1" stopColor={color} stopOpacity="0" />
              </radialGradient>
              <ellipse cy="-12" rx="39" ry="25" opacity="0.72" />
              <g style={shift(0.25)}>
                <ellipse cx="-16" cy="-29" rx="32" ry="26" opacity="0.68" />
              </g>
              <g style={shift(0.55)}>
                <ellipse
                  cx="17"
                  cy="-24"
                  rx="39"
                  ry="23"
                  transform="rotate(-12)"
                />
              </g>
              <g style={shift(1)}>
                <ellipse cx="6" cy="-43" rx="25" ry="21" opacity="0.48" />
              </g>
            </g>
          );
        })}
      {visible.map((p) => (
        <line
          key={p.site.aqs}
          x1={p.x}
          y1={p.y}
          x2={p.bx}
          y2={p.by}
          stroke={p.color}
          strokeWidth={1.5}
          pointerEvents="none"
        />
      ))}
      {visible.map((p) => {
        const active = p.site.aqs === selected;
        const dot = p.width >= 100;
        const textX = p.bx + (dot ? 6 : 0);
        const close = visible.some(
          (q) => q !== p && Math.hypot(p.x - q.x, p.y - q.y) < 22,
        );
        const radius = close ? 4.5 : compact ? 6 : 8;
        return (
          <g
            key={p.site.aqs}
            data-pin={p.site.aqs}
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
                r={radius + (close ? 3 : 5)}
                fill="none"
                stroke="#076453"
                strokeWidth="2.5"
                pointerEvents="none"
              />
            )}
            <circle
              cx={p.x}
              cy={p.y}
              r={radius}
              fill={p.token === null ? "white" : p.color}
              stroke={p.token === null ? p.color : "white"}
              strokeWidth={close ? 1 : 2}
              pointerEvents={surface === "map" ? "none" : "all"}
            />
            <rect
              className="badge"
              x={p.bx - p.width / 2}
              y={p.by - p.height / 2}
              rx="8"
              width={p.width}
              height={p.height}
              fill={active ? "#143832" : "white"}
            />
            {dot && (
              <circle
                cx={p.bx - p.width / 2 + 11}
                cy={p.by}
                r="4"
                fill={p.token === null ? "none" : p.color}
                stroke={active ? "white" : p.color}
              />
            )}
            <text
              x={textX}
              y={p.by + (compact ? -3 : 4.5)}
              textAnchor="middle"
              fill={active ? "white" : "#143832"}
            >
              {p.site.name}{" "}
              <tspan x={compact ? textX : undefined} dy={compact ? 16 : 0}>
                {p.value}
              </tspan>
            </text>
          </g>
        );
      })}
    </>
  );
}
