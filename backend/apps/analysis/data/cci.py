"""
ESA CCI / Copernicus C3S land cover: one global map per year, 1992 to 2020, 300 m, with rainfed and irrigated cropland
apart. Read from Microsoft Planetary Computer's cloud-optimised files (no key); only the window around the area.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from django.conf import settings
from django.core.cache import cache

from .base import DatasetUnavailable, cache_lock, part_path

COLLECTION = "esa-cci-lc"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{COLLECTION}"
FIRST, LAST = 1992, 2020
RES = 1 / 360                     # degrees, from 180° W, 90° N
CITATION = "ESA Climate Change Initiative Land Cover v2.0.7 (1992 to 2015) and Copernicus Climate Change Service v2.1.1 (2016 to 2020)"


def window(bbox):
    w, s, e, n = bbox
    c0, c1 = int(np.floor((w + 180) / RES)), int(np.ceil((e + 180) / RES))
    r0, r1 = int(np.floor((90 - n) / RES)), int(np.ceil((90 - s) / RES))
    return r0, c0, r1 - r0, c1 - c0


def grid(bbox):
    from affine import Affine

    from ..ops import grid as G
    r0, c0, rows, cols = window(bbox)
    return G.Grid("EPSG:4326", Affine(RES, 0, -180 + c0 * RES, 0, -RES, 90 - r0 * RES), (rows, cols))


def files(bbox):
    """{year: [url]} of the maps over bbox (one search for all years)."""
    from .land import _get_json
    out, body = {}, {"collections": [COLLECTION], "bbox": list(bbox), "limit": 250}
    try:
        while body:
            page = _get_json(STAC, body)
            for f in page.get("features", []):
                out.setdefault(int(str(f["properties"]["start_datetime"])[:4]), []).append(f["assets"]["lccs_class"]["href"])
            following = next((x for x in page.get("links", []) if x.get("rel") == "next"), None)
            body = following.get("body") if following else None
        token = cache.get(f"pc-token:{COLLECTION}")
        if not token:
            token = _get_json(TOKEN)["token"]
            cache.set(f"pc-token:{COLLECTION}", token, 30 * 60)
    except (OSError, ValueError, KeyError) as exc:
        raise DatasetUnavailable("The land cover data service (Planetary Computer) didn't answer. Try again in a few minutes.") from exc
    return {y: [f"{u}?{token}" for u in sorted(urls)] for y, urls in out.items()}


def read(year, bbox, urls):
    """uint8 land cover classes of a year on grid(bbox); 0 = no data. urls: files(bbox)[year]."""
    import rasterio
    from rasterio.windows import Window
    r0, c0, rows, cols = window(bbox)
    key = hashlib.sha1(json.dumps([year, r0, c0, rows, cols]).encode()).hexdigest()[:20]
    folder = Path(settings.DATA_DIR) / "cache" / "cci_lc"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{year}_{key}.npz"
    with cache_lock(path):
        if path.exists():
            try:
                return np.load(path)["a"]
            except (OSError, ValueError, KeyError):
                path.unlink(missing_ok=True)
        out = np.zeros((rows, cols), "uint8")
        env = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_RETRY_DELAY": "1", "GDAL_HTTP_TIMEOUT": "60"}
        try:
            with rasterio.Env(**env):
                for url in urls:
                    with rasterio.open(f"/vsicurl/{url}") as src:
                        tr, tc = round((90 - src.transform.f) / RES), round((src.transform.c + 180) / RES)
                        a0, a1, b0, b1 = max(tr, r0), min(tr + src.height, r0 + rows), max(tc, c0), min(tc + src.width, c0 + cols)
                        if a1 > a0 and b1 > b0:
                            out[a0 - r0:a1 - r0, b0 - c0:b1 - c0] = src.read(1, window=Window(b0 - tc, a0 - tr, b1 - b0, a1 - a0))
        except rasterio.errors.RasterioError as exc:
            raise DatasetUnavailable(f"The land cover map of {year} couldn't be read. Try again in a few minutes.") from exc
        part = part_path(path, ".part.npz")
        np.savez_compressed(part, a=out)
        part.replace(path)
        return out
