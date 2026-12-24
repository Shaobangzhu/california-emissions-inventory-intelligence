import BaseElevationLayer, {
  type FetchTileOptions,
} from "@arcgis/core/layers/BaseElevationLayer.js";
import type ElevationLayer from "@arcgis/core/layers/ElevationLayer.js";
import type { ElevationTileData } from "@arcgis/core/layers/support/types.js";
import ArcGISError from "@arcgis/core/core/Error.js";
import { isAbortError } from "@arcgis/core/core/promiseUtils.js";

const TERRAIN_EXAGGERATION = 6;

function exaggerate(tile: ElevationTileData): ElevationTileData {
  const { width, height, noDataValue } = tile;
  // Return a fresh SDK tile description, without the source's cached bounds.
  const values =
    tile.values instanceof Float32Array
      ? tile.values.slice()
      : Array.from(tile.values);
  for (let i = 0; i < values.length; i++) {
    const z = values[i]!;
    if (Number.isFinite(z) && z !== noDataValue)
      values[i] = z * TERRAIN_EXAGGERATION;
  }
  return { width, height, noDataValue, values };
}

export async function exaggeratedTerrain(
  source: ElevationLayer,
  signal: AbortSignal,
  fail: () => void,
) {
  await source.load({ signal });
  signal.throwIfAborted();
  const Terrain = BaseElevationLayer.createSubclass({
    properties: { copyright: null },
    async fetchTile(
      level: number,
      row: number,
      column: number,
      options?: FetchTileOptions,
    ) {
      const request = options?.signal;
      try {
        request?.throwIfAborted();
        const tile = await source.fetchTile(level, row, column, options);
        request?.throwIfAborted();
        return exaggerate(tile);
      } catch (error) {
        // An unavailable LOD lets SceneView use a coarser parent tile.
        const missingDetail =
          level > 0 &&
          error instanceof ArcGISError &&
          error.name === "tile-map:tile-unavailable";
        if (!request?.aborted && !isAbortError(error) && !missingDetail)
          queueMicrotask(fail);
        throw error;
      }
    },
    destroy() {
      source.destroy();
    },
  });
  return new Terrain({
    tileInfo: source.tileInfo,
    spatialReference: source.spatialReference,
    fullExtent: source.fullExtent,
    copyright: source.copyright,
    title: source.title,
  }) as BaseElevationLayer;
}
