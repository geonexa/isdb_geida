"""
JRC Global Surface Water v1.4 (Landsat, 30 m): the yearly maps 1984-2021 and how often each place was water. Only the
window around the area is read from JRC's tiled GeoTIFFs; windows are cached.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from django.conf import settings

from .base import DatasetUnavailable

YEARLY = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GSWE/YearlyClassification/LATEST/tiles/yearlyClassification{y}/yearlyClassification{y}{sep}{row:010d}-{col:010d}.tif"
OCCURRENCE = "https://storage.googleapis.com/global-surface-water/downloads2021/occurrence/occurrence_{lon}_{lat}v1_4_2021.tif"
FIRST, LAST = 1984, 2021
RES, TILE = 0.00025, 40000           # degrees; pixels per tile side, from 180° W, 80° N
UNKNOWN, LAND, SEASONAL, PERMANENT = 0, 1, 2, 3


def _url(what, row, col):
    if what == "occurrence":
        lon, lat = -180 + col * RES, 80 - row * RES
        return OCCURRENCE.format(lon=f"{abs(lon):.0f}{'W' if lon < 0 else 'E'}", lat=f"{abs(lat):.0f}{'S' if lat < 0 else 'N'}")
    return YEARLY.format(y=what, sep="_" if what == 2021 else "-", row=row, col=col)


def window(bbox):
    """(row, column, rows, columns) of the global 30 m grid covering bbox."""
    w, s, e, n = bbox
    c0, c1 = int(np.floor((w + 180) / RES)), int(np.ceil((e + 180) / RES))
    r0, r1 = int(np.floor((80 - n) / RES)), int(np.ceil((80 - s) / RES))
    return r0, c0, r1 - r0, c1 - c0


def grid(bbox):
    from affine import Affine

    from ..ops import grid as G
    r0, c0, rows, cols = window(bbox)
    return G.Grid("EPSG:4326", Affine(RES, 0, -180 + c0 * RES, 0, -RES, 80 - r0 * RES), (rows, cols))


def read(what, bbox):
    """
    uint8 array of a year's map (UNKNOWN, LAND, SEASONAL or PERMANENT water) or, with what="occurrence", the share of
    the time each pixel was water (0-100). Raises DatasetUnavailable when JRC's files can't be read.
    """
    import rasterio
    from rasterio.windows import Window

    key = hashlib.sha1(json.dumps([what, window(bbox)]).encode()).hexdigest()[:20]
    folder = Path(settings.DATA_DIR) / "cache" / "jrc_water"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{key}.npz"
    if path.exists():
        try:
            return np.load(path)["a"]
        except (OSError, ValueError, KeyError):
            path.unlink(missing_ok=True)
    r0, c0, rows, cols = window(bbox)
    out = np.zeros((rows, cols), "uint8")
    env = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
           "GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_RETRY_DELAY": "1", "GDAL_HTTP_TIMEOUT": "60"}
    try:
        with rasterio.Env(**env):
            for tr in range(r0 // TILE * TILE, r0 + rows, TILE):
                for tc in range(c0 // TILE * TILE, c0 + cols, TILE):
                    a0, a1, b0, b1 = max(tr, r0), min(tr + TILE, r0 + rows), max(tc, c0), min(tc + TILE, c0 + cols)
                    with rasterio.open(f"/vsicurl/{_url(what, tr, tc)}") as src:
                        out[a0 - r0:a1 - r0, b0 - c0:b1 - c0] = src.read(1, window=Window(b0 - tc, a0 - tr, b1 - b0, a1 - a0))
    except rasterio.errors.RasterioError as exc:
        raise DatasetUnavailable(f"JRC's surface water files couldn't be read ({what}).") from exc
    if what == "occurrence":
        out[out > 100] = 0
    part = path.with_suffix(".part.npz")
    np.savez_compressed(part, a=out)
    part.replace(path)
    return out
