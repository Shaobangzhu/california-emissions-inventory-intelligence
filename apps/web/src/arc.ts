import { lngLatToXY } from "@arcgis/core/geometry/support/webMercatorUtils.js";
import config from "@arcgis/core/config.js";
import Map from "@arcgis/core/Map.js";
import Basemap from "@arcgis/core/Basemap.js";
import Graphic from "@arcgis/core/Graphic.js";
import Point from "@arcgis/core/geometry/Point.js";
import Extent from "@arcgis/core/geometry/Extent.js";
import FeatureLayer from "@arcgis/core/layers/FeatureLayer.js";
import UniqueValueRenderer from "@arcgis/core/renderers/UniqueValueRenderer.js";
import SimpleMarkerSymbol from "@arcgis/core/symbols/SimpleMarkerSymbol.js";
import MapView from "@arcgis/core/views/MapView.js";
import * as reactive from "@arcgis/core/core/reactiveUtils.js";
import "@arcgis/core/assets/esri/themes/light/main.css";
import type { Point as StationPoint } from "./ranking";

config.assetsPath = new URL("/arc-assets", location.origin).href;
// Never surface provider diagnostics containing authenticated resource URLs.
config.log.level = "none";

function symbols(points: StationPoint[]) {
  return new UniqueValueRenderer({
    field: "aqs",
    uniqueValueInfos: points.map(({ site, token, color }) => ({
      value: site.aqs,
      label: site.name,
      symbol: new SimpleMarkerSymbol({
        style: "circle",
        size: 12,
        color: token === null ? [255, 255, 255, 0.4] : color,
        outline: { width: 2, color: token === null ? "#526c66" : "white" },
      }),
    })),
  });
}

export async function mount(
  container: HTMLDivElement,
  points: StationPoint[],
  select: (id: string) => void,
  signal: AbortSignal,
  fail: () => void,
  apiKey?: string,
) {
  signal.throwIfAborted();
  const layer = new FeatureLayer({
    objectIdField: "oid",
    geometryType: "point",
    spatialReference: { wkid: 4326 },
    popupEnabled: false,
    fields: [
      { name: "oid", type: "oid" },
      { name: "aqs", type: "string" },
      { name: "station", type: "string" },
    ],
    source: points.map(
      ({ site }) =>
        new Graphic({
          geometry: new Point({
            longitude: +site.lon,
            latitude: +site.lat,
            spatialReference: { wkid: 4326 },
          }),
          attributes: {
            oid: Number(site.aqs),
            aqs: site.aqs,
            station: site.name,
          },
        }),
    ),
    renderer: symbols(points),
  });
  if (apiKey) config.apiKeys.basemapStyles = apiKey;
  const base = apiKey
    ? new Basemap({ style: { id: "arcgis/light-gray", apiKey } })
    : null;
  const map = new Map({ basemap: base, layers: [layer] });
  const [xmin, ymin] = lngLatToXY(-117.68, 33.42);
  const [xmax, ymax] = lngLatToXY(-115.9, 34.15);
  const extent = new Extent({
    xmin,
    xmax,
    ymin,
    ymax,
    spatialReference: { wkid: 3857 },
  });
  const view = new MapView({
    container,
    map,
    spatialReference: { wkid: 3857 },
    extent,
    popupEnabled: false,
    constraints: { rotationEnabled: false, snapToZoom: false },
    attributionVisible: true,
    ui: { components: [] },
  });
  let highlight: { remove: () => void } | undefined;
  let ticket = 0;
  const failActive = () => {
    if (!signal.aborted) fail();
  };
  container.addEventListener("webglcontextlost", failActive, {
    capture: true,
    signal,
  });
  const watch = reactive.watch(
    () => view.fatalError,
    (e) => {
      if (e) failActive();
    },
  );
  const errors = view.on("layerview-create-error", failActive);
  signal.addEventListener(
    "abort",
    () => {
      ticket++;
      watch.remove();
      errors.remove();
      highlight?.remove();
      view.destroy();
      if (apiKey) config.apiKeys.basemapStyles = undefined;
    },
    { once: true },
  );
  if (base) await base.loadAll();
  signal.throwIfAborted();
  await view.when();
  signal.throwIfAborted();
  const layerView = await view.whenLayerView(layer);
  await reactive.whenOnce(() => !layerView.updating, { signal });
  signal.throwIfAborted();
  if (view.fatalError || layerView.suspended)
    throw new Error("Layer unavailable");
  view.on("click", async (event) => {
    const current = ++ticket;
    try {
      const hit = await view.hitTest(event, { include: [layer] });
      const top = hit.results.find(
        (x) => x.type === "graphic" && x.graphic.layer === layer,
      );
      if (current === ticket && top?.type === "graphic")
        select(top.graphic.attributes.aqs);
    } catch {
      failActive();
    }
  });
  return {
    update(next: StationPoint[], id: string) {
      ticket++;
      layer.renderer = symbols(next);
      highlight?.remove();
      highlight = layerView.highlight(Number(id));
    },
    reset() {
      void view.goTo(extent, { animate: false }).catch(() => {});
    },
    zoom(by: number) {
      view.zoom += by;
    },
  };
}
