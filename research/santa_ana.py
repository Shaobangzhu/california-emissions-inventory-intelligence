"""Rebuild one browser wind field offline from the pinned NOAA HRRR byte range."""

import hashlib
import json
from pathlib import Path
import sys

import eccodes as ec
import numpy as np
from pyproj import Proj

SHA = "87cba8efeeda11380222c69ff66e0dcf5c7493941814000a2133ddccb4a60da3"


def decode(stream, name):
    msg = ec.codes_grib_new_from_file(stream)
    try:
        expected = dict(
            shortName=name,
            validityDate=20231030,
            validityTime=1500,
            stepRange="0",
            typeOfLevel="heightAboveGround",
            level=10,
            units="m s**-1",
            gridType="lambert",
            Nx=1799,
            Ny=1059,
            DxInMetres=3000,
            DyInMetres=3000,
            LoVInDegrees=262.5,
            Latin1InDegrees=38.5,
            Latin2InDegrees=38.5,
            LaDInDegrees=38.5,
            latitudeOfFirstGridPointInDegrees=21.138123,
            longitudeOfFirstGridPointInDegrees=237.280472,
            uvRelativeToGrid=1,
            radius=6371229,
            scanningMode=64,
            numberOfMissing=0,
        )
        for key, value in expected.items():
            if ec.codes_get(msg, key) != value:
                raise ValueError(f"Unexpected {key}: {ec.codes_get(msg, key)}")
        return ec.codes_get_values(msg).reshape(1059, 1799)
    finally:
        ec.codes_release(msg)


def extract(path):
    with path.open("rb") as stream:
        data = stream.read()
        if hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError("Wrong HRRR subset. Supply only bytes 44636969-49400198.")
        stream.seek(0)
        u, v = decode(stream, "10u"), decode(stream, "10v")
    proj = Proj(proj="lcc", lat_1=38.5, lat_2=38.5, lat_0=38.5, lon_0=-97.5, R=6371229)
    x0, y0 = proj(-122.719528, 21.138123)
    # Rotate grid-relative vectors at the native nodes BEFORE resampling.
    x, y = np.meshgrid(np.arange(1799), np.arange(1059))
    lon, _ = proj(x0 + x * 3000, y0 + y * 3000, inverse=True)
    angle = np.sin(np.radians(38.5)) * np.radians(lon + 97.5)
    east = u * np.cos(angle) + v * np.sin(angle)
    north = v * np.cos(angle) - u * np.sin(angle)
    west, south, step, width, height = -118.2, 33.0, 0.03, 101, 56
    lon, lat = np.meshgrid(
        west + np.arange(width) * step, south + np.arange(height) * step
    )
    x, y = proj(lon, lat)
    i, j = (x - x0) / 3000, (y - y0) / 3000
    a, b = i.astype(int), j.astype(int)
    if i.min() < 0 or j.min() < 0 or i.max() >= 1798 or j.max() >= 1058:
        raise ValueError("Outside native domain")
    dx, dy = i - a, j - b

    def sample(grid):
        return (1 - dy) * ((1 - dx) * grid[b, a] + dx * grid[b, a + 1]) + dy * (
            (1 - dx) * grid[b + 1, a] + dx * grid[b + 1, a + 1]
        )

    wind = np.stack([sample(east), sample(north)], axis=-1)
    if not np.isfinite(wind).all():
        raise ValueError("Invalid wind")
    return dict(
        utc="2023-10-30T15:00:00Z",
        west=west,
        south=south,
        step=step,
        width=width,
        height=height,
        uvCms=np.rint(wind * 100).astype(int).ravel().tolist(),
    )


if __name__ == "__main__":
    print(json.dumps(extract(Path(sys.argv[1])), separators=(",", ":")))
