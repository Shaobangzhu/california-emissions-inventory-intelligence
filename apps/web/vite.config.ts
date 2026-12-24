import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import {
  cpSync,
  mkdirSync,
  symlinkSync,
  existsSync,
  realpathSync,
} from "node:fs";
import { resolve } from "node:path";

const assets = resolve("node_modules/@arcgis/core/assets");
const publicDir = resolve("node_modules/.ceii-public");
const target = resolve(publicDir, "arc-assets");
mkdirSync(publicDir, { recursive: true });
if (!existsSync(target)) symlinkSync(assets, target, "dir");
if (realpathSync(target) !== assets)
  throw new Error("Unexpected ArcGIS assets directory");
export default defineConfig(({ mode }) => ({
  ...(mode === "public" && {
    envDir: false,
    define: {
      "import.meta.env.VITE_ARCGIS_API_KEY": '""',
      "import.meta.env.VITE_API_BASE_URL": '""',
    },
  }),
  publicDir,
  // Both schema modules only declare validators. Drop the unused contract.
  build: {
    rolldownOptions: {
      treeshake: {
        moduleSideEffects: [
          { test: /\/src\/(contracts|snapshot)\.ts$/, sideEffects: false },
        ],
      },
    },
  },
  plugins: [
    react(),
    {
      name: "local-licenses",
      writeBundle() {
        for (const [pkg, file, label] of [
          ["@arcgis/core", "LICENSE.md", "esri"],
          ["@fontsource-variable/fraunces", "LICENSE", "fraunces"],
          ["@fontsource-variable/dm-sans", "LICENSE", "dm-sans"],
        ]) {
          cpSync(
            "node_modules/" + pkg + "/" + file,
            "dist/" + label + "-license.txt",
          );
        }
      },
    },
  ],
  test: { environment: "jsdom" },
}));
