import { z } from "zod";
import * as c from "./contracts";
import { apiOrigin } from "./origin";
export type Kind = "inventory" | "monitoring";
type Id = z.infer<typeof c.dustId> | z.infer<typeof c.airId>;
type Filters = Record<string, string>;
export class Conflict extends Error {}
export function ensure(valid: unknown): asserts valid {
  if (!valid) throw new Error("The response is incomplete or inconsistent.");
}
const errors: Record<string, string> = {
  database_unavailable: "Database unavailable.",
  inventory_unavailable: "The inventory snapshot could not be verified.",
  inventory_disabled: "Inventory preview is disabled.",
  monitoring_disabled: "Monitoring preview is disabled.",
  monitoring_unavailable: "The monitoring snapshot could not be verified.",
  exports_disabled: "Downloads are unavailable in this research demo.",
  invalid_request: "The service rejected the request.",
  not_found: "The endpoint is missing.",
  method_not_allowed: "This request is unsupported.",
};
function checkIdentity(body: unknown, id: Id) {
  if (
    !body ||
    typeof body !== "object" ||
    !("version" in body) ||
    !("mode" in body) ||
    body.mode !== id.mode ||
    body.version !== id.version ||
    ("dataset" in id &&
      (!("dataset" in body) ||
        !("run" in body) ||
        body.dataset !== id.dataset ||
        body.run !== id.run))
  )
    throw new Conflict("The selected version changed.");
}
export async function request(
  kind: Kind,
  name: string,
  signal: AbortSignal,
  filters: Filters = {},
  id?: Id,
) {
  const base = apiOrigin();
  ensure(base);
  const url = new URL(
    "/api/v1/" + (name.startsWith("exports/") ? name : kind + "/" + name),
    base,
  );
  url.search = new URLSearchParams(filters).toString();
  const response = await fetch(url.href, {
    cache: "no-store",
    redirect: "error",
    credentials: "omit",
    signal,
    headers: id
      ? {
          [kind === "inventory" ? "Inventory-Version" : "Monitoring-Version"]:
            id.version,
        }
      : {},
  });
  if (response.status === 409)
    throw new Conflict("The selected version changed.");
  if (response.status !== 200) {
    const data: unknown = await response.json().catch(() => null);
    const code =
      data && typeof data === "object" && "error" in data
        ? String(data.error)
        : "";
    throw new Error(
      Object.hasOwn(errors, code)
        ? errors[code]
        : "Service error (HTTP " + response.status + ").",
    );
  }
  return response;
}
export function message(error: unknown) {
  if (error instanceof Error && error.name === "TimeoutError")
    return "The request timed out.";
  if (error instanceof TypeError) return "The service is unreachable.";
  if (error instanceof SyntaxError || error instanceof z.ZodError)
    return "Invalid response from the service.";
  return error instanceof Error ? error.message : "Data unavailable.";
}
export async function select(kind: Kind, signal: AbortSignal) {
  const response = await request(
    kind,
    "status",
    AbortSignal.any([signal, AbortSignal.timeout(8000)]),
  );
  ensure(
    response.headers.get("content-type")?.split(";")[0] === "application/json",
  );
  const data: unknown = await response.json();
  if (c.disabled.safeParse(data).success) return null;
  if (kind === "monitoring") return c.airId.parse(data);
  const id = c.dustId.parse(data);
  if (id.version !== id.dataset + "." + id.run)
    throw new Conflict("Inconsistent inventory identity.");
  return id;
}

// A generation lives only for the active view. Sequential reads stay within
// the two-connection budget even while the independent readiness probe runs.
export class Reader {
  private pending = new Map<string, Promise<unknown>>();
  constructor(
    readonly kind: Kind,
    readonly id: Id,
    readonly signal: AbortSignal,
  ) {}
  async get<T extends z.ZodType>(
    name: string,
    schema: T,
    filters: Filters = {},
  ): Promise<z.output<T>> {
    const key = name + "?" + new URLSearchParams(filters);
    let read = this.pending.get(key);
    if (!read) {
      read = this.load(name, filters).finally(() => this.pending.delete(key));
      this.pending.set(key, read);
    }
    return schema.parse(await read);
  }
  private async load(name: string, filters: Filters) {
    this.signal.throwIfAborted();
    const response = await request(
      this.kind,
      name,
      AbortSignal.any([this.signal, AbortSignal.timeout(8000)]),
      filters,
      this.id,
    );
    ensure(
      response.headers.get("content-type")?.split(";")[0] ===
        "application/json",
    );
    const body: unknown = await response.json();
    this.signal.throwIfAborted();
    checkIdentity(body, this.id);
    return body;
  }
}

function csvRows(raw: string) {
  // The fixed export vocabulary has no quoted fields in this edition.
  const keys = Object.keys(c.exported.shape);
  const lines = raw.split("\r\n");
  // CSV order follows the server model, independently of schema key order.
  const header = lines.shift()?.split(",") ?? [];
  ensure(
    lines.pop() === "" &&
      header.length === keys.length &&
      keys.every((k) => header.includes(k)),
  );
  return lines.map((line) => {
    const fields = line.split(",");
    ensure(fields.length === header.length && !/["\r\n]/.test(line));
    return Object.fromEntries(
      fields.map((v, i) => [
        header[i],
        v === "true"
          ? true
          : v === "false"
            ? false
            : v === ""
              ? null
              : header[i] === "year"
                ? Number(v)
                : v,
      ]),
    );
  });
}
export async function download(
  reader: Reader,
  format: "csv" | "json",
  filters: Filters,
  signal: AbortSignal,
) {
  ensure(reader.id.mode === "local_preview");
  const filename = "ceii-roads." + format;
  const res = await request(
    "inventory",
    "exports/inventory." + format,
    AbortSignal.any([reader.signal, signal, AbortSignal.timeout(9000)]),
    filters,
    reader.id,
  );
  ensure(
    res.headers.get("content-disposition") ===
      'attachment; filename="' + filename + '"' &&
      res.headers.get("content-type")?.split(";")[0] ===
        (format === "csv" ? "text/csv" : "application/json"),
  );
  const blob = await res.blob();
  ensure(blob.size > 0 && blob.size <= 131072);
  const raw = await blob.text();
  const rows: unknown = format === "csv" ? csvRows(raw) : JSON.parse(raw);
  ensure(Array.isArray(rows) && rows.length === (filters.road ? 1 : 4));
  const roads = new Set<string>();
  for (const row of rows) {
    checkIdentity(row, reader.id);
    const parsed = c.exported.parse(row);
    ensure(
      parsed.pollutant === filters.pollutant &&
        parsed.path === filters.path &&
        (!filters.road || parsed.road === filters.road) &&
        !roads.has(parsed.road),
    );
    roads.add(parsed.road);
  }
  reader.signal.throwIfAborted();
  signal.throwIfAborted();
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  try {
    link.click();
  } finally {
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
}
