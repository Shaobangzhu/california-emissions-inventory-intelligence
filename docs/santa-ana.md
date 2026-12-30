# Santa Ana winds over Riverside County

Open the [live 3D map](https://13.184.127.99/) and switch off **Station haze** to see the modeled wind alone. Since [V1.2.1](public-demo.md#current-deployment), the public Overview starts with both layers enabled and loads **Santa Ana Winds** once the scene is ready. Private research still requires manual activation of 3D and wind.

## Visual walkthrough

These screenshots capture the locally accepted V1.2 build from [PR #12](https://github.com/Shaobangzhu/california-emissions-inventory-intelligence/pull/12). Both views use the same wind analysis. Only the PM selection and viewport differ.

### Desktop · PM₁₀ annual average

[![Six PM₁₀ stations and modeled wind over Riverside County](images/ceii-santa-ana.webp)](images/ceii-santa-ana.webp)

Mecca averaged **44.0 µg/m³** and Lake Elsinore **20.8 µg/m³**. Turn off **Santa Ana Winds** and compare the labels. Both readings stay the same. Turn wind back on and rotate the scene to follow the arrows through the pass near Banning.

### Mobile · PM₂.₅ highest day

<img src="images/ceii-santa-ana-mobile.webp" width="320" alt="Three PM₂.₅ peak readings and three hollow markers for unreported stations, with both map layers enabled">

Mira Loma, Rubidoux and Palm Springs show their highest daily averages. Banning, Lake Elsinore and Mecca have no reported PM₂.₅ values in this dataset. Their hollow markers have no haze, even where wind lines are visible.

## What the map shows

The [National Weather Service, San Diego weather history](https://www.weather.gov/media/sgx/documents/weatherhistory.pdf#page=175) records Santa Ana winds for October 29–31, 2023. This establishes the event window. Local winds can differ across the Inland Empire.

CEII uses one [NOAA HRRR](https://rapidrefresh.noaa.gov/hrrr/) surface analysis at **October 30, 2023, 08:00 PDT (15:00 UTC)**. It estimates horizontal wind 10 m above ground on a native 3 km grid. Arrows point downwind. Faster pulses indicate stronger modeled winds. The analysis stays fixed as the pulses repeat.

- SceneView projects streamlines onto the displayed ground. The 6× vertical exaggeration affects only terrain presentation. The field has no vertical velocity, time evolution or particle trajectories.
- PM values are annual averages or highest daily averages for 2023. Peak dates may differ. These summaries cannot describe PM at the chosen hour. Unreported sites have no haze. Colors, opacity, readings and ranks retain their original PM rules.
- No dispersion, source attribution, causal wind effect, health assessment or concentration between monitors can be inferred. The separate paved road dust estimates play no role in this view.

## One reproducible field

Use a fresh temporary directory outside the checkout. The [NOAA archive index](https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20231030/conus/hrrr.t15z.wrfsfcf00.grib2.idx) identifies surface analysis records 77 and 78 (UGRD and VGRD), ending before record 79. Keep the subset and generated JSON out of Git. From the repository root on Linux, the optional offline conversion requires only a separate research environment.

```sh
set -eu
d=$(mktemp -d)
source_url=https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20231030/conus/hrrr.t15z.wrfsfcf00.grib2
curl -fsSL "$source_url.idx" -o "$d/index"
echo "272b894ce07fcac3d4d0ec7175bb3e87958aee0d47fb562956fb38b97555bd12  $d/index" | sha256sum -c -
sed -n '77,79p' "$d/index"
curl -fsSL --range 44636969-49400198 --max-filesize 4763230 "$source_url" -o "$d/wind.grib"
echo "87cba8efeeda11380222c69ff66e0dcf5c7493941814000a2133ddccb4a60da3  $d/wind.grib" | sha256sum -c -
python3 -m venv "$d/venv"
"$d/venv/bin/python" -m pip install eccodes==2.51.0 eccodeslib==2.50.2.38 numpy==2.5.5 pyproj==3.8.0
file="$d/ceii-wind-20231030T15Z.json"
"$d/venv/bin/python" research/santa_ana.py "$d/wind.grib" > "$file"
echo "e1132575c945d30d54c4fb6a786c86893173abf078767d688bae1a25b6b416ea  $file" | sha256sum -c -
```

The [extractor](../research/santa_ana.py) checks the input hash, reference grid, timestamp, height, missing values and units. It rotates grid-relative vectors at native Lambert conformal nodes to geographic east and north using meridian convergence. Bilinear resampling gives 101 × 56 nodes at 0.03° intervals from 118.20° W, 33.00° N to 115.20° W, 34.65° N. The JSON stores signed east/north pairs rounded to cm/s, west to east within each row, starting in the south. Resampling adds no local detail.

## Rendering and limits

The browser bilinearly interpolates the geographic east and north components without rotating them again. It converts to m/s and retains the magnitude before normalizing direction. Each deterministic seed advances downwind for up to 24 midpoint steps of at most 1,600 m. Integration stops at the grid edge, invalid samples, winds below 1 m/s, abrupt reversals, unreliable terrain projections, occlusion or abrupt screen jumps. The display limits length to 1.75 seed spacings (1.45 below 600 px), thins overlapping runs and rounds only adjacent valid segments within 2 px of each corner.

Mean midpoint speed `s` maps to `clamp(17 + 8.2 × s, 25, 115)` CSS pixels per second. The cycle uses projected polyline length divided by this velocity. To prevent flicker, the shortest cycle ranges from 1.15 s for the slowest winds to 0.9 s for the fastest. This slows short pulses while retaining speed differences on comparable paths. Timing and spacing are illustrative. They provide no atmospheric travel time.

During camera motion or terrain updates, the view reprojects every other cached track. It keeps the previous cycle if the projected duration changes by less than 10%. Terrain and sight-line checks for these tracks run at most every 80 ms. Between checks, samples that shift more than 12 px are omitted. Fast moves or a new extent can temporarily leave few or no lines. The full field is redrawn after 140 ms of settled camera and ground. Visibility checks at discrete points cannot resolve every small ridge.

With both switches on, the station haze core stays anchored. SceneView projects a short local downwind step on the displayed surface. Three wisps shift by 25%, 55% and 100% of a screen offset in that direction. The offset is capped at 17 CSS pixels or 20% of the nearest reported station gap, whichever is smaller. Narrow screens and weaker winds reduce it further. This symbol conveys no travel distance or downwind concentration. Reduced motion keeps static arrows and disables the 360 ms haze transition. The owner approved the V1.2 local visual and scientific review with all five design findings closed. V1.2.1 changed the public startup defaults and retained the same wind field and PM snapshot.

## Local acceptance

Serve the pinned JSON at `/assets/ceii-wind-20231030T15Z.json` on the same origin as the frontend. For local preview, copy it into the temporary build's `dist/assets/` after building. A normal build alone does not include it. Deliver this asset separately and [verify its served bytes](public-demo.md#wind-overlay-verification). No change to the PM snapshot, API or database is required.

1. Open the configured public Overview. Confirm one wind request after 3D startup, six visible stations and both switches on. Orbit, reset and expand. At north-up, look for generally southwestward flow near Mira Loma and roughly eastward flow near Palm Springs. Compare the model directions, not individual screen angles on steep slopes.
2. Check all four switch combinations. Compare PM10 and PM2.5 with wind off and on. No haze appears at unreported stations. Check that selection and station numbers stay intact.
3. With reduced motion, confirm static arrows. Block the wind JSON, retry, then unblock and retry. The station view must remain available. Disable wind, choose **View in 2D** and confirm the wind switch and overlay disappear. Return with **View in 3D** and verify wind stays off. A fresh public visit restores both defaults.
