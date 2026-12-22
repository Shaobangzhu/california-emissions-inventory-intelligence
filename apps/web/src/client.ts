export type State =
  "pending" | "ready" | "database" | "invalid" | "timeout" | "unreachable";

export async function inspect(signal: AbortSignal): Promise<State> {
  const base = import.meta.env.VITE_API_BASE_URL;
  if (
    !base ||
    !URL.canParse(base) ||
    new URL(base).origin !== base ||
    !/^https?:/.test(base)
  )
    return "unreachable";
  const deadline = AbortSignal.timeout(6000);
  try {
    for (const [path, expected] of [
      ["health", "live"],
      ["ready", "ready"],
    ] as const) {
      const response = await fetch(`${base}/${path}`, {
        signal: AbortSignal.any([signal, deadline]),
        cache: "no-store",
      });
      if (!response.headers.get("content-type")?.includes("application/json"))
        return "invalid";
      const body: unknown = await response.json();
      if (!body || typeof body !== "object" || !("status" in body))
        return "invalid";
      if (
        path === "ready" &&
        response.status === 503 &&
        body.status === "unavailable"
      )
        return "database";
      if (response.status !== 200 || body.status !== expected) return "invalid";
    }
    return "ready";
  } catch (error) {
    if (
      deadline.aborted ||
      (error instanceof Error && error.name === "TimeoutError")
    )
      return "timeout";
    return error instanceof SyntaxError ? "invalid" : "unreachable";
  }
}
