import { expect, it, vi } from "vitest";
import ElevationLayer from "@arcgis/core/layers/ElevationLayer.js";
import TileInfo from "@arcgis/core/layers/support/TileInfo.js";
import ArcGISError from "@arcgis/core/core/Error.js";
import { exaggeratedTerrain } from "./terrain";

function fixture() {
  const source = new ElevationLayer({
    copyright: "Synthetic terrain",
    tileInfo: TileInfo.create(),
  });
  const load = vi.spyOn(source, "load").mockResolvedValue(source);
  const tile = {
    width: 4,
    height: 2,
    noDataValue: -9999,
    values: new Float32Array([
      100,
      3256,
      -49,
      0,
      -9999,
      NaN,
      Infinity,
      -Infinity,
    ]),
  };
  const fetch = vi.spyOn(source, "fetchTile").mockResolvedValue(tile);
  const fail = vi.fn();
  const { signal } = new AbortController();
  return { source, load, tile, fetch, fail, signal };
}

it("scales each valid World Elevation sample once and owns only the display copy", async () => {
  const { source, load, tile, fetch, fail, signal } = fixture();
  const original = tile.values.slice();
  const terrain = await exaggeratedTerrain(source, signal, fail);
  expect(load).toHaveBeenCalledWith({ signal });
  expect(terrain.type).toBe("base-elevation");
  expect(terrain.tileInfo).toBe(source.tileInfo);
  expect(terrain.spatialReference).toBe(source.spatialReference);
  expect(terrain.fullExtent).toBe(source.fullExtent);
  expect(terrain).toHaveProperty("copyright", source.copyright);
  const options = { noDataValue: -9999, signal: new AbortController().signal };
  const first = await terrain.fetchTile(8, 104, 45, options);
  const second = await terrain.fetchTile(8, 104, 45, options);
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(fetch).toHaveBeenCalledWith(8, 104, 45, options);
  expect(fetch.mock.calls[0]![3]).toBe(options);
  expect(first).toEqual({
    ...tile,
    values: new Float32Array([
      600,
      19536,
      -294,
      0,
      -9999,
      NaN,
      Infinity,
      -Infinity,
    ]),
  });
  expect(second).toEqual(first);
  expect(second.values).not.toBe(first.values);
  expect(tile.values).toEqual(original);
  expect(fail).not.toHaveBeenCalled();
  terrain.destroy();
  expect(source.destroyed).toBe(true);
});

it("leaves missing samples and a fractional NoData sentinel intact", async () => {
  const { source, fetch, fail, signal } = fixture();
  const terrain = await exaggeratedTerrain(source, signal, fail);
  fetch.mockResolvedValueOnce({
    width: 3,
    height: 1,
    noDataValue: -9999.9,
    values: { length: 3, 0: -9999.9, 2: -0.25 },
  });
  const tile = await terrain.fetchTile(8, 104, 45);
  expect(tile.values).toEqual([-9999.9, undefined, -1.5]);
  expect(tile.noDataValue).toBe(-9999.9);
  terrain.destroy();
});

it("preserves in-flight cancellation and lets the SDK handle missing detail", async () => {
  const { source, fetch, fail, signal } = fixture();
  const terrain = await exaggeratedTerrain(source, signal, fail);
  const controller = new AbortController();
  const pending = terrain.fetchTile(9, 208, 90, { signal: controller.signal });
  controller.abort();
  await expect(pending).rejects.toBe(controller.signal.reason);
  expect(fetch.mock.calls[0]![3]?.signal).toBe(controller.signal);
  const missing = new ArcGISError("tile-map:tile-unavailable", "Missing LOD");
  fetch.mockRejectedValueOnce(missing);
  await expect(terrain.fetchTile(9, 208, 90)).rejects.toBe(missing);
  expect(fail).not.toHaveBeenCalled();
  terrain.destroy();
});

it("rejects failed startup and reports tile failures even after startup", async () => {
  const { source, load, fetch, fail, signal } = fixture();
  const error = new Error("Synthetic failure");
  load.mockRejectedValueOnce(error);
  await expect(exaggeratedTerrain(source, signal, fail)).rejects.toBe(error);
  const terrain = await exaggeratedTerrain(source, signal, fail);
  fetch.mockRejectedValueOnce(error);
  await expect(terrain.fetchTile(8, 104, 45)).rejects.toBe(error);
  expect(fail).toHaveBeenCalledOnce();
  const root = new ArcGISError("tile-map:tile-unavailable", "No root tile");
  fetch.mockRejectedValueOnce(root);
  await expect(terrain.fetchTile(0, 0, 0)).rejects.toBe(root);
  expect(fail).toHaveBeenCalledTimes(2);
  terrain.destroy();
});
