"""
River flood depth for return periods of 10 to 500 years (JRC, Copernicus CEMS-GloFAS flood hazard v2.1, 90 m), and the
permanent water the maps were filled with. Only the window around the area is read from JRC's tiles; windows are cached.
JRC's server is closed at times (e.g. two weeks from 22 December 2026): the same tiles are then read from their copy on
Source Cooperative (an unofficial one, compared with JRC's: same tiles, same results).
"""
import hashlib
import json
import logging
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from django.conf import settings

from .base import DatasetUnavailable, cache_lock, part_path

BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-GLOFAS/flood_hazard"
COPY = "https://data.source.coop/nlebovits/jrc-glofas"
PERIODS = (10, 20, 50, 75, 100, 200, 500)
WATER = "water"
RES = 1 / 1200                      # degrees
SOURCE = {"id": "jrc_flood_hazard", "title": "River flood hazard maps v2.1 (JRC, CEMS-GloFAS)", "kind": "raster", "resolution": "90 m",
          "reference_date": "2024", "citation": "Baugh et al. (2024), European Commission JRC, CEMS-GloFAS flood hazard maps v2.1",
          "licence": "ODbL 1.0", "source": BASE}


log = logging.getLogger(__name__)


def _urls(what, tile):
    """Where a tile is: JRC's server, then the copy."""
    if what == WATER:
        name = f"{tile}_permanent_water.tif"
        return f"{BASE}/Permanent_WaterBodies/{name}", f"{COPY}/permanent-water/{tile}/{name}"
    name = f"{tile}_RP{what}_depth.tif"
    return f"{BASE}/RP{what}/{name}", f"{COPY}/depth-rp{what}/{tile}/{name}"


@lru_cache(maxsize=1)
def _tiles():
    """{name: (west, south, east, north)} of JRC's tiles: 10° each, named by their north-west corner."""
    out = {}
    for name in (Path(__file__).with_name("flood_tiles.txt")).read_text().split():
        ns, lat, ew, lon = re.fullmatch(r"ID\d+_([NS])(\d+)_([EW])(\d+)", name).groups()
        n, w = int(lat) * (1 if ns == "N" else -1), int(lon) * (1 if ew == "E" else -1)
        out[name] = (w, n - 10, w + 10, n)
    return out


def tiles(bbox):
    """Names of the tiles over bbox (lon/lat), such as ID150_N10_E30."""
    m = 0.03                            # the tiles' edges are up to 0.024° off the whole degrees
    return [name for name, (w, s, e, n) in _tiles().items()
            if w - m < bbox[2] and e + m > bbox[0] and s - m < bbox[3] and n + m > bbox[1]]


def _open(what, tile):
    import rasterio
    first, copy = _urls(what, tile)
    try:
        return rasterio.open(f"/vsicurl/{first}")
    except rasterio.errors.RasterioError as exc:
        log.warning("JRC's flood tile %s can't be read (%s): using the copy", tile, exc)
        return rasterio.open(f"/vsicurl/{copy}")


def read(what, bbox):
    """
    (float32 array, transform) in lon/lat over bbox: the water depth in metres of a return period, NaN where it stays
    dry; or, with what="water", 1 on permanent water. Raises DatasetUnavailable when JRC's files can't be read.
    """
    import rasterio
    from affine import Affine
    from rasterio.merge import merge

    # Whole pixels, so every map of an area has the same grid.
    w, s, e, n = (np.floor(bbox[0] / RES), np.floor(bbox[1] / RES), np.ceil(bbox[2] / RES), np.ceil(bbox[3] / RES))
    bounds, shape = (w * RES, s * RES, e * RES, n * RES), (int(n - s), int(e - w))
    transform = Affine(RES, 0, bounds[0], 0, -RES, bounds[3])
    key = hashlib.sha1(json.dumps([str(what), int(w), int(s), int(e), int(n)]).encode()).hexdigest()[:20]
    path = Path(settings.DATA_DIR) / "cache" / "flood" / f"{key}.npz"
    path.parent.mkdir(parents=True, exist_ok=True)
    with cache_lock(path):
        if path.exists():
            try:
                return np.load(path)["a"], transform
            except (OSError, ValueError, KeyError):
                path.unlink(missing_ok=True)
        env = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
               "GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_RETRY_DELAY": "1", "GDAL_HTTP_TIMEOUT": "60", "GDAL_HTTP_CONNECTTIMEOUT": "10"}
        out, sources = np.full(shape, np.nan, "float32"), []
        try:
            with rasterio.Env(**env):
                sources = [_open(what, t) for t in tiles(bbox)]
                if sources:
                    nodata = sources[0].nodata
                    a = merge(sources, bounds=bounds, res=RES, nodata=nodata)[0][0][:shape[0], :shape[1]].astype("float32")
                    a[a == nodata] = np.nan
                    out[:a.shape[0], :a.shape[1]] = a
        except (OSError, ValueError, KeyError, rasterio.errors.RasterioError) as exc:
            raise DatasetUnavailable("JRC's flood maps couldn't be read, from JRC or from the copy. Try again later.") from exc
        finally:
            for src in sources:
                src.close()
        part = part_path(path, ".part.npz")
        np.savez_compressed(part, a=out)
        part.replace(path)
    return out, transform
