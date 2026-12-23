import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Service } from "./Service";
import { select } from "./api";
import { inspect } from "./client";

const fetchMock = vi.fn<typeof fetch>();
const reply = (status: string, code = 200) =>
  Response.json({ status }, { status: code });

beforeEach(() => {
  vi.stubEnv("VITE_API_BASE_URL", "http://127.0.0.1:8000");
  vi.stubGlobal("fetch", fetchMock.mockReset());
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it.each(["same-origin", "http://127.0.0.1:8000", "https://study.example.org"])(
  "uses %s for both probes and scientific clients",
  async (setting) => {
    vi.stubEnv("VITE_API_BASE_URL", setting);
    const base = setting === "same-origin" ? window.location.origin : setting;
    const signal = new AbortController().signal;
    fetchMock
      .mockResolvedValueOnce(reply("live"))
      .mockResolvedValueOnce(reply("ready"));
    expect(await inspect(signal)).toBe("ready");
    for (const kind of ["inventory", "monitoring"] as const) {
      fetchMock.mockResolvedValueOnce(
        Response.json({ mode: "disabled", publication_authorized: false }),
      );
      expect(await select(kind, signal)).toBeNull();
    }
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      base + "/health",
      base + "/ready",
      base + "/api/v1/inventory/status",
      base + "/api/v1/monitoring/status",
    ]);
  },
);

it.each([
  "",
  "/",
  "same-origin/",
  "https://example.org/path",
  "ftp://example.org",
])("rejects an invalid API setting %s before fetching", async (setting) => {
  vi.stubEnv("VITE_API_BASE_URL", setting);
  const signal = new AbortController().signal;
  expect(await inspect(signal)).toBe("unreachable");
  await expect(select("inventory", signal)).rejects.toThrow();
  expect(fetchMock).not.toHaveBeenCalled();
});

it("announces the pending check, failure and keyboard retry", async () => {
  const user = userEvent.setup();
  fetchMock
    .mockResolvedValueOnce(reply("live"))
    .mockResolvedValueOnce(reply("unavailable", 503))
    .mockResolvedValueOnce(reply("live"))
    .mockResolvedValueOnce(reply("ready"));
  render(<Service />);
  expect(screen.getByRole("status").textContent).toMatch(/Checking/);
  await screen.findByText(/Database unavailable/);
  await user.tab();
  expect(document.activeElement).toBe(
    screen.getByRole("button", { name: "Retry check" }),
  );
  await user.keyboard("{Enter}");
  await screen.findByText(/Database ready/);
});

it("cancels superseded checks and ignores late results", async () => {
  const slow = Promise.withResolvers<Response>();
  fetchMock
    .mockReturnValueOnce(slow.promise)
    .mockResolvedValueOnce(reply("live"))
    .mockResolvedValueOnce(reply("ready"));
  render(<Service />);
  await userEvent.click(screen.getByRole("button"));
  await screen.findByText(/Database ready/);
  expect(fetchMock.mock.calls[0]?.[1]?.signal?.aborted).toBe(true);
  slow.resolve(reply("bad"));
  await new Promise((resolve) => setTimeout(resolve, 10));
  expect(screen.getByRole("status").textContent).toMatch(/Database ready/);
});

it.each(["wrong status", "invalid JSON", "unexpected readiness"])(
  "reports %s",
  async (mode) => {
    if (mode === "unexpected readiness")
      fetchMock.mockResolvedValueOnce(reply("live"));
    fetchMock.mockResolvedValueOnce(
      mode === "invalid JSON"
        ? new Response("{", { headers: { "Content-Type": "application/json" } })
        : reply("wrong"),
    );
    render(<Service />);
    await screen.findByText("Invalid API response");
  },
);

it.each([
  ["TimeoutError", "Service check timed out"],
  ["TypeError", "API unreachable"],
])("handles %s", async (name, message) => {
  fetchMock.mockRejectedValueOnce(Object.assign(new Error(), { name }));
  render(<Service />);
  await screen.findByText(message);
});
