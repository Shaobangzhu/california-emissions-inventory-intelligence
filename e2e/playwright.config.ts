import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:4173";
const api = "http://127.0.0.1:8000";
export default defineConfig({
  workers: 1,
  retries: 0,
  use: { baseURL, browserName: "chromium" },
  webServer: [
    {
      cwd: "../apps/api",
      command:
        "uv run --locked uvicorn ceii.main:test_app --factory --host 127.0.0.1 --port 8000 --no-access-log",
      url: api + "/health",
      timeout: 30000,
      reuseExistingServer: false,
    },
    {
      cwd: "../apps/web",
      env: { VITE_API_BASE_URL: api, VITE_ARCGIS_API_KEY: "" },
      command:
        "npm run build && npm run preview -- --host 127.0.0.1 --port 4173",
      url: baseURL,
      timeout: 60000,
      reuseExistingServer: false,
    },
  ],
});
