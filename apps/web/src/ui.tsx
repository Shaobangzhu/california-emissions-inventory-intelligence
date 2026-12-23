import { Link, useSearchParams } from "react-router";
import type { ReactNode } from "react";
import type { Size } from "./contracts";
export const pm = (size: Size) => (size === "PM10" ? "PM₁₀" : "PM₂.₅");
export const fmt = (v: string | number | null, d = 2) =>
  v === null
    ? "Undefined"
    : Number(v).toLocaleString("en-US", {
        minimumFractionDigits: d,
        maximumFractionDigits: d,
      });
export const signed = (v: string | null, d = 2) =>
  v === null
    ? "Undefined (zero reference)"
    : (+v > 0 ? "+" : "") + fmt(v, d) + "%";
export function useSize(): Size {
  const [q] = useSearchParams();
  return q.get("pm") === "fine" ? "PM2.5" : "PM10";
}
export function Go({ to, children }: { to: string; children: ReactNode }) {
  const size = useSize();
  return (
    <Link to={to + (size === "PM2.5" ? "?pm=fine" : "")}>{children} →</Link>
  );
}
export function Switch() {
  const size = useSize();
  const [params, set] = useSearchParams();
  return (
    <div className="tabs" role="group" aria-label="Particle size">
      {(["PM10", "PM2.5"] as const).map((s) => (
        <button
          key={s}
          aria-label={s}
          aria-pressed={s === size}
          onClick={() => {
            if (s === "PM10") params.delete("pm");
            else params.set("pm", "fine");
            set(params, { replace: true });
          }}
        >
          {pm(s)}
        </button>
      ))}
    </div>
  );
}
export function Title({
  topic,
  head,
  children,
  toggle = false,
}: {
  topic: string;
  head: ReactNode;
  children: ReactNode;
  toggle?: boolean;
}) {
  return (
    <div className="title">
      <div className="eyebrow">Riverside County, CA / 2023 / {topic}</div>
      <div className="between">
        <h1>{head}</h1>
        {toggle && <Switch />}
      </div>
      <p className="lead">{children}</p>
    </div>
  );
}
export function Pending({
  error,
  retry,
}: {
  error: string;
  retry: () => void;
}) {
  return (
    <div className="notice" aria-live="polite">
      {error || "Checking the selected data…"}{" "}
      {error && (
        <button className="link" onClick={retry}>
          Retry data
        </button>
      )}
    </div>
  );
}
export function Table({
  label,
  heads,
  rows,
}: {
  label: string;
  heads: string[];
  rows: ReactNode[][];
}) {
  return (
    <div className="scroll" tabIndex={0} role="region" aria-label={label}>
      <table aria-label={label}>
        <thead>
          <tr>
            {heads.map((h) => (
              <th scope="col" key={h}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((x, j) => (
                <td key={j}>{x ?? "Not applicable"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Bar({
  v,
  max = 100,
  color = "#0b7061",
}: {
  v: number;
  max?: number;
  color?: string;
}) {
  return (
    <span aria-hidden className="track">
      <span
        style={{ width: (max ? (100 * v) / max : 0) + "%", background: color }}
      />
    </span>
  );
}
