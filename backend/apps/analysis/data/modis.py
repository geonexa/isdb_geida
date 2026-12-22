"""
MODIS (NASA, collection 6.1) values read from Microsoft Planetary Computer's cloud-optimised files: vegetation indices
every 16 days (Terra, 250 m, from 2000) and land surface temperature every 8 days (Aqua, 1 km, from mid 2002; data/periods.py says to which year it can be compared). No key
is needed. Only the window around the area is read; one file per year and area is kept in the cache.
"""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from django.conf import settings
from django.core.cache import cache

from .base import DatasetUnavailable, cache_lock, part_path

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/modiseuwest/modis-061-cogs"
# MODIS' sinusoidal grid: equal-area, tiles of 1,111,950 m from the top left of the world.
CRS = "+proj=sinu +lon_0=0 +x_0=0 +y_0=0 +R=6371007.181 +units=m +no_defs"
TILE_M, LEFT, TOP = 1111950.5196666666, -20015109.354, 10007554.677
AT_ONCE = 12


@dataclass(frozen=True)
class Band:
    collection: str
    prefix: str             # the satellite's files: MOD = Terra, MYD = Aqua
    asset: str
    pixels: int             # per tile side
    step: int               # days between dates
    fill: int
    scale: float
    offset: float = 0.0
    quality: str = ""       # asset with the pixel reliability; 0 (good) and 1 (usable) are kept


BANDS = {
    "ndvi": Band("modis-13Q1-061", "MOD13Q1", "250m_16_days_NDVI", 4800, 16, -3000, 0.0001, quality="250m_16_days_pixel_reliability"),
    "evi": Band("modis-13Q1-061", "MOD13Q1", "250m_16_days_EVI", 4800, 16, -3000, 0.0001, quality="250m_16_days_pixel_reliability"),
    "lst_day": Band("modis-11A2-061", "MYD11A2", "LST_Day_1km", 1200, 8, 0, 0.02, -273.15),
    "lst_night": Band("modis-11A2-061", "MYD11A2", "LST_Night_1km", 1200, 8, 0, 0.02, -273.15),
}


def slots(band):
    """The first day of the year of each date of a band: 1, 17, 33, … or 1, 9, 17, …"""
    return list(range(1, 366, BANDS[band].step))


def window(band, bbox):
    """(row, column, rows, columns) on the band's world grid of the pixels around bbox (lon/lat), one spare on each side."""
    from rasterio.warp import transform_bounds
    px = TILE_M / BANDS[band].pixels
    w, s, e, n = transform_bounds("EPSG:4326", CRS, *bbox, densify_pts=51)
    c0, c1 = int(np.floor((w - LEFT) / px)) - 1, int(np.ceil((e - LEFT) / px)) + 1
    r0, r1 = int(np.floor((TOP - n) / px)) - 1, int(np.ceil((TOP - s) / px)) + 1
    return r0, c0, r1 - r0, c1 - c0


def grid(band, bbox):
    from affine import Affine

    from ..ops import grid as G
    px = TILE_M / BANDS[band].pixels
    r0, c0, rows, cols = window(band, bbox)
    return G.Grid(CRS, Affine(px, 0, LEFT + c0 * px, 0, -px, TOP - r0 * px), (rows, cols))


def _items(band, year, bbox):
    """{(day of the year, h, v): {asset: url}} of the year's files over bbox, the newest version of each."""
    from .land import _get_json
    b = BANDS[band]
    body = {"collections": [b.collection], "bbox": list(bbox), "limit": 250, "datetime": f"{year}-01-01T00:00:00Z/{year}-12-31T23:59:59Z"}
    found = {}                      # by the name: many files of 2024 don't say which satellite they are from
    while body:
        page = _get_json(STAC, body)
        for f in page.get("features", []):
            parts = f["id"].split(".")                      # MOD13Q1.A2024001.h21v08.061.2024018...
            if parts[0] != b.prefix or not parts[1].startswith(f"A{year}") or b.asset not in f["assets"]:
                continue
            key = (int(parts[1][5:]), int(parts[2][1:3]), int(parts[2][4:6]))
            if key not in found or f["id"] > found[key][0]:
                found[key] = (f["id"], {a: f["assets"][a]["href"] for a in (b.asset, b.quality) if a in f["assets"]})
        following = next((x for x in page.get("links", []) if x.get("rel") == "next"), None)
        body = following.get("body") if following else None
    return found


def _token():
    from .land import _get_json
    token = cache.get("pc-token:modis")
    if not token:
        token = _get_json(TOKEN)["token"]
        cache.set("pc-token:modis", token, 30 * 60)         # they last about an hour
    return token


def _read(url, token, rows, cols):
    """A window of one tile, or None when the file can't be read."""
    import rasterio
    from rasterio.windows import Window
    env = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_RETRY_DELAY": "1", "GDAL_HTTP_TIMEOUT": "60"}
    try:
        with rasterio.Env(**env), rasterio.open(f"/vsicurl/{url}?{token}") as src:
            return src.read(1, window=Window(cols[0], rows[0], cols[1] - cols[0], rows[1] - rows[0]))
    except rasterio.errors.RasterioError:
        return None


def read_year(band, year, bbox):
    """
    The values of one year on grid(band, bbox): float32 [date, row, column] with one layer for each of slots(band),
    NaN where the satellite saw no usable ground (clouds) or nothing is published yet. Raises DatasetUnavailable when
    the service doesn't answer.
    """
    b, days = BANDS[band], slots(band)
    r0, c0, rows, cols = window(band, bbox)
    try:
        items = _items(band, year, bbox)
        token = _token() if items else ""
    except (OSError, ValueError, KeyError) as exc:
        raise DatasetUnavailable("The MODIS data service (Planetary Computer) didn't answer. Try again in a few minutes.") from exc
    key = hashlib.sha1(json.dumps([band, year, r0, c0, rows, cols, sorted(v[0] for v in items.values())]).encode()).hexdigest()[:20]
    folder = Path(settings.DATA_DIR) / "cache" / "modis"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{band}_{year}_{key}.npz"
    with cache_lock(path):
        raw = None
        if path.exists():
            try:
                raw = np.load(path)["a"]
            except (OSError, ValueError, KeyError):
                path.unlink(missing_ok=True)
        if raw is None:
            raw, failed = np.full((len(days), rows, cols), b.fill, "int32"), []

            def one(entry):
                (day, h, v), (name, urls) = entry
                a0, a1 = max(r0, v * b.pixels), min(r0 + rows, (v + 1) * b.pixels)
                b0, b1 = max(c0, h * b.pixels), min(c0 + cols, (h + 1) * b.pixels)
                if day not in days or a1 <= a0 or b1 <= b0:
                    return
                inside = (a0 - v * b.pixels, a1 - v * b.pixels), (b0 - h * b.pixels, b1 - h * b.pixels)
                values = _read(urls[b.asset], token, *inside)
                good = _read(urls[b.quality], token, *inside) if b.quality else None
                if values is None or (b.quality and good is None):
                    failed.append(name)
                    return
                values = values.astype("int32")
                if good is not None:
                    values[(good != 0) & (good != 1)] = b.fill
                raw[days.index(day), a0 - r0:a1 - r0, b0 - c0:b1 - c0] = values

            with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
                list(pool.map(one, items.items()))
            if failed and len(failed) > 0.1 * len(items):
                raise DatasetUnavailable(f"Too many MODIS files of {year} couldn't be read. Try again in a few minutes.")
            if not failed:                                  # a year with gaps is read again next time
                part = part_path(path, ".part.npz")
                np.savez_compressed(part, a=raw)
                part.replace(path)
    return np.where(raw == b.fill, np.nan, raw * b.scale + b.offset).astype("float32")
