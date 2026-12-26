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
import type { RequestInterceptor } from "@arcgis/core/request/types.js";
import * as reactive from "@arcgis/core/core/reactiveUtils.js";
import "@arcgis/core/assets/esri/themes/light/main.css";
import {
  movingStreams,
  stationLean,
  streamlines,
  type Track,
  type Wind,
} from "./wind";
import type { Frame } from "./StationMarks";
import type { Point as StationPoint } from "./ranking";

config.assetsPath = new URL("/arc-assets", location.origin).href;
// Never surface provider diagnostics containing authenticated resource URLs.
config.log.level = "none";

const OVERVIEW_TILT = 45;
const RIDGE_TILT = 36;
const OVERVIEW_PADDING = 1.26;
const WIND_CHECK_MS = 80;
const WIND_SETTLE_MS = 140;
const MAX_UNCHECKED_DRIFT_PX = 12;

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

function stations(points: StationPoint[]) {
  return new FeatureLayer({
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
      ({ site }, index) =>
        new Graphic({
          geometry: new Point({
            longitude: +site.lon,
            latitude: +site.lat,
            spatialReference: { wkid: 4326 },
          }),
          attributes: {
            oid: index + 1,
            aqs: site.aqs,
            station: site.name,
          },
        }),
    ),
    renderer: symbols(points),
  });
}

// An old view may finish tearing down after another opt-in with the same key.
let keyOwner: AbortSignal | undefined;

export async function mount(
  container: HTMLDivElement,
  points: StationPoint[],
  select: (id: string) => void,
  signal: AbortSignal,
  fail: () => void,
  apiKey?: string,
  scene = false,
  project?: (frame: Frame) => void,
) {
  signal.throwIfAborted();
  const [sceneModule, terrainModule] = scene
    ? await Promise.all([
        import("@arcgis/core/views/SceneView.js"),
        import("./terrain"),
      ])
    : [];
  signal.throwIfAborted();
  if (apiKey) {
    keyOwner = signal;
    config.apiKeys.basemapStyles = apiKey;
    signal.addEventListener(
      "abort",
      () => {
        if (keyOwner !== signal) return;
        config.apiKeys.basemapStyles = undefined;
        keyOwner = undefined;
      },
      { once: true },
    );
  }
  const base = apiKey
    ? new Basemap({
        // The vector base leaves relief to the scene's own elevation and sun.
        style: {
          id: scene ? "arcgis/topographic/base" : "arcgis/light-gray",
          apiKey,
        },
      })
    : null;
  const layer = scene ? null : stations(points);
  const map = new Map({
    basemap: base,
    layers: layer ? [layer] : [],
    ...(scene && { ground: "world-elevation" }),
  });
  const spatialReference = { wkid: 3857 };
  const locations = points.map(({ site }) => {
    const [x, y] = lngLatToXY(+site.lon, +site.lat);
    return {
      aqs: site.aqs,
      point: new Point({ x, y, spatialReference }),
      lon: +site.lon,
      lat: +site.lat,
    };
  });
  const xs = locations.map(({ point }) => point.x);
  const ys = locations.map(({ point }) => point.y);
  const [xmin, ymin] = lngLatToXY(-117.68, 33.42);
  const [xmax, ymax] = lngLatToXY(-115.9, 34.15);
  const extent = scene
    ? new Extent({
        xmin: Math.min(...xs),
        xmax: Math.max(...xs),
        ymin: Math.min(...ys),
        ymax: Math.max(...ys),
        spatialReference,
      }).expand(OVERVIEW_PADDING)
    : new Extent({ xmin, xmax, ymin, ymax, spatialReference });
  // The southeast corner is closer to the camera and projects farther out.
  if (scene) extent.offset(extent.width * 0.03, -extent.height * 0.04);
  const options = {
    container,
    map,
    spatialReference,
    extent,
    popupEnabled: false,
    attributionVisible: true,
    ui: { components: [] },
  };
  const failActive = () => {
    if (!signal.aborted) fail();
  };
  const discard = () => map.destroy();
  signal.addEventListener("abort", discard, { once: true });
  if (terrainModule) {
    await map.ground.load({ signal });
    signal.throwIfAborted();
    const terrain = map.ground.layers.at(0);
    if (terrain?.type !== "elevation" || !terrain.url)
      throw new Error("Terrain unavailable");
    const interceptor: RequestInterceptor = {
      urls: [terrain.url, terrain.url.replace(/^\/\//, "https://")],
      before({ requestOptions }) {
        requestOptions.authMode = "anonymous";
      },
    };
    const { interceptors } = config.request;
    interceptors.push(interceptor);
    signal.addEventListener(
      "abort",
      () => {
        const index = interceptors.indexOf(interceptor);
        if (index >= 0) interceptors.splice(index, 1);
      },
      { once: true },
    );
    // Transfer ownership of the SDK's world-elevation source before rendering.
    const surface = await terrainModule.exaggeratedTerrain(
      terrain,
      signal,
      failActive,
    );
    signal.throwIfAborted();
    map.ground.layers = [surface];
    map.ground.surfaceColor = "#e9e7df";
  }
  const SceneView = sceneModule?.default;
  const view = SceneView
    ? new SceneView({
        ...options,
        environment: {
          lighting: {
            type: "sun",
            date: new Date("2023-10-01T23:00:00Z"),
            cameraTrackingEnabled: false,
            directShadowsEnabled: false,
          },
          starsEnabled: false,
        },
      })
    : new MapView({
        ...options,
        constraints: { rotationEnabled: false, snapToZoom: false },
      });

  signal.removeEventListener("abort", discard);
  signal.addEventListener("abort", () => view.destroy(), { once: true });
  container.addEventListener("webglcontextlost", failActive, {
    capture: true,
    signal,
  });
  view.addHandles([
    reactive.when(() => view.fatalError, failActive),
    view.on("layerview-create-error", failActive),
  ]);
  await Promise.all([
    base?.loadAll(),
    scene && map.ground.loadAll(),
    view.when(),
  ]);
  signal.throwIfAborted();
  if (view.fatalError) throw new Error("View unavailable");

  const home = { target: extent, tilt: OVERVIEW_TILT, heading: 0 };
  const immediate = { animate: false, signal };
  let inOverview = true;
  let ticket = 0;
  let wind: Wind | undefined;
  if (view.type === "3d") {
    base?.baseLayers.forEach((layer) => {
      layer.opacity = 0.78;
    });
    await view.goTo(home, immediate);
    signal.throwIfAborted();
    // SceneView retains camera altitude on resize. Refit the actual viewport
    // only while the user is still in the overview.
    let resize: number | undefined;
    view.addHandles([
      { remove: () => clearTimeout(resize) },
      reactive.when(
        () => view.interacting,
        () => {
          inOverview = false;
        },
      ),
      reactive.watch(
        () => [view.width, view.height],
        () => {
          clearTimeout(resize);
          if (!inOverview || !view.width || !view.height) return;
          resize = window.setTimeout(() => {
            if (inOverview && !signal.aborted)
              void view.goTo(home, immediate).catch(navigationFailed);
          }, 120);
        },
      ),
    ]);
    await reactive.whenOnce(
      () => view.groundView.elevationSampler && !view.groundView.updating,
      { signal },
    );
    signal.throwIfAborted();
    const layers = view.groundView.layerViews;
    const ground = layers.at(0);
    if (
      layers.length !== 1 ||
      ground?.layer.type !== "base-elevation" ||
      ground.suspended
    )
      throw new Error("Terrain unavailable");
    view.addHandles(
      reactive.on(() => view.groundView.elevationSampler, "changed", redraw),
    );
  } else if (layer) {
    const layerView = await view.whenLayerView(layer);
    await reactive.whenOnce(() => !layerView.updating, { signal });
    signal.throwIfAborted();
    if (layerView.suspended) throw new Error("Layer unavailable");
    view.addHandles(
      view.on("click", async (event) => {
        const current = ++ticket;
        try {
          const hit = await view.hitTest(event, { include: [layer] });
          const top = hit.results.find(
            (x) => x.type === "graphic" && x.graphic.layer === layer,
          );
          if (!signal.aborted && current === ticket && top?.type === "graphic")
            select(top.graphic.attributes.aqs);
        } catch {
          failActive();
        }
      }),
    );
  }

  // The sampler already includes exaggeration and may write z into its input.
  function surfacePoint(point: Point) {
    if (view.type !== "3d") return point;
    const sampler = view.groundView.elevationSampler;
    const anchor = sampler?.queryElevation(point.clone());
    return anchor &&
      Number.isFinite(anchor.z) &&
      anchor.z !== sampler?.noDataValue
      ? anchor
      : null;
  }

  type WindPoint = { x: number; y: number; anchor: Point };
  let tracks: Track<WindPoint>[] = [];
  let checked = new WeakMap<Point, WindPoint>();
  let nextCheck = 0;
  let settle: number | undefined;
  function resetTracks() {
    clearTimeout(settle);
    tracks = [];
    checked = new WeakMap();
    nextCheck = 0;
  }
  view.addHandles({ remove: resetTracks });
  function navigationFailed() {
    if (wind && !signal.aborted && !view.destroyed && view.stationary) {
      resetTracks();
      redraw();
    }
  }

  function checkWind(point: Point): WindPoint | undefined {
    const anchor = surfacePoint(point);
    if (!anchor) return;
    const s = view.toScreen(anchor);
    if (
      !s ||
      !(s.x >= 0 && s.y >= 0 && s.x <= view.width && s.y <= view.height)
    )
      return;
    const hit = view.toMap(s);
    if (
      !hit ||
      !(Math.hypot(hit.x - point.x, hit.y - point.y) <= 5 * view.resolution)
    )
      return;
    return { x: s.x, y: s.y, anchor };
  }
  function windScreen({ lon, lat }: { lon: number; lat: number }) {
    const [x, y] = lngLatToXY(lon, lat);
    return checkWind(new Point({ x, y, spatialReference }));
  }
  function windLines(rebuild: boolean): Frame["streams"] {
    if (!wind || view.type !== "3d") return;
    const ready = view.stationary && !view.groundView.updating;
    if (ready && rebuild) {
      tracks = streamlines(
        wind,
        view.width,
        view.height,
        view.resolution * 0.83,
        (x, y) => {
          const p = view.toMap({ x, y });
          return p && p.longitude != null && p.latitude != null
            ? { lon: p.longitude, lat: p.latitude }
            : undefined;
        },
        windScreen,
      );
      nextCheck = 0;
      return tracks;
    }
    // Coalesce elevation and resize events into one settled integration.
    if (ready) settle = window.setTimeout(() => draw(true), WIND_SETTLE_MS);
    const now = performance.now();
    const refresh = now >= nextCheck;
    if (refresh) {
      nextCheck = now + WIND_CHECK_MS;
      checked = new WeakMap();
    }
    // Reproject on every camera change. Only the slower checks sample
    // elevations and cast rays. Omit points moving too far between checks.
    const preview = movingStreams(
      tracks,
      view.width,
      view.height,
      ({ anchor }) => {
        if (refresh) {
          const q = checkWind(anchor);
          if (q) checked.set(anchor, q);
          return q;
        }
        const last = checked.get(anchor);
        if (!last) return;
        const s = view.toScreen(last.anchor);
        if (
          s &&
          Math.hypot(s.x - last.x, s.y - last.y) <= MAX_UNCHECKED_DRIFT_PX
        )
          return s;
      },
    );
    return preview.length ? preview : undefined;
  }

  function redraw() {
    draw(false);
  }
  function draw(rebuild: boolean) {
    if (!project || signal.aborted || view.destroyed) return;
    clearTimeout(settle);
    const field = view.type === "3d" ? wind : undefined;
    let occluded = false;
    const positions = locations.flatMap(({ point, aqs, lon, lat }) => {
      const anchor = surfacePoint(point);
      if (!anchor) return [];
      const screen = view.toScreen(anchor);
      if (
        !screen ||
        screen.x < 0 ||
        screen.x > view.width ||
        screen.y < 0 ||
        screen.y > view.height
      )
        return [];
      if (view.type === "3d") {
        // A foreground ridge can intercept the ray. Allow a few pixels for
        // differences between the sampled surface and the rendered mesh.
        const hit = view.toMap(screen);
        if (
          hit &&
          Math.hypot(hit.x - point.x, hit.y - point.y) > 5 * view.resolution
        ) {
          occluded = true;
          return [];
        }
      }
      const lean =
        field &&
        stationLean(
          field,
          { lon, lat },
          screen,
          Math.min(1000, view.resolution * 12),
          windScreen,
        );
      return [{ aqs, x: screen.x, y: screen.y, lean }];
    });
    // Reuse the existing sight lines, once, after terrain refinement. Keep the
    // clearer angle for subsequent resets without overriding free navigation.
    if (
      view.type === "3d" &&
      inOverview &&
      occluded &&
      home.tilt === OVERVIEW_TILT &&
      Math.abs(view.camera.tilt - OVERVIEW_TILT) < 0.1 &&
      view.stationary &&
      !view.groundView.updating
    ) {
      home.tilt = RIDGE_TILT;
      void view.goTo(home, immediate).catch(redraw);
      return;
    }
    project({
      w: view.width,
      h: view.height,
      positions,
      streams: windLines(rebuild),
      // Resizing for the legend also clears stationary. Only navigation
      // should interrupt a wind toggle's local wisp transition.
      moving: view.navigating || !!view.animation,
    });
  }
  view.addHandles(
    reactive.watch(
      () => [
        view.type === "3d" ? view.camera : view.viewpoint,
        view.width,
        view.height,
        view.type === "3d" && view.stationary && !view.groundView.updating,
      ],
      redraw,
      { initial: true },
    ),
  );

  const motion = () => ({
    animate: !window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    duration: 650,
    signal,
  });
  let rendered = points;
  let selected: string | undefined;
  return {
    setWind(next: Wind | undefined) {
      if (signal.aborted || view.destroyed) return;
      resetTracks();
      wind = next;
      redraw();
    },
    update(next: StationPoint[], id: string) {
      if (signal.aborted) return;
      if (selected !== id) ticket++;
      selected = id;
      if (layer && next.some((p, i) => p.color !== rendered[i]?.color)) {
        layer.renderer = symbols(next);
        rendered = next;
      }
    },
    focus(id: string) {
      const point = locations.find((p) => p.aqs === id)?.point;
      if (view.type !== "3d" || !point || signal.aborted) return;
      inOverview = false;
      // Let SceneView drape off-screen targets when no sample is available.
      const target = surfacePoint(point) ?? point;
      void view
        .goTo(
          { target, zoom: 11, tilt: Math.min(view.camera.tilt, RIDGE_TILT) },
          motion(),
        )
        .catch(navigationFailed);
    },
    north() {
      if (view.type !== "3d" || signal.aborted) return;
      const north = {
        target: view.center,
        heading: 0,
        tilt: view.camera.tilt,
        scale: view.scale,
      };
      void view.goTo(north, motion()).catch(navigationFailed);
    },
    reset() {
      if (signal.aborted) return;
      inOverview = true;
      if (view.type === "3d")
        void view.goTo(home, motion()).catch(navigationFailed);
      else void view.goTo(extent, immediate).catch(() => {});
    },
    zoom(by: number) {
      inOverview = false;
      if (!signal.aborted) view.zoom += by;
    },
  };
}
