"""
Earthquakes: the USGS catalogue of past events (ComCat), and the shaking to expect (GEM Global Seismic Hazard Map 2023.1:
peak ground acceleration on rock with a 10% chance of being exceeded in 50 years, about 5 km).
"""
import csv
import hashlib
import io
import json
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from django.conf import settings

from .base import DatasetUnavailable, cache_lock, part_path

USGS = "https://earthquake.usgs.gov/fdsnws/event/1/query"
GEM = "https://zenodo.org/api/records/8409647/files/GEM-GSHM_PGA-475y-rock_v2023.zip/content"
GEM_TIF = "v2023_1_pga_475_rock_3min.tif"
MAX_AGE = 7 * 24 * 3600
LIMIT = 20_000                      # the most events the service returns
CATALOGUE = {"id": "usgs_earthquakes", "title": "Earthquake catalogue (USGS ComCat)", "kind": "vector", "resolution": "points",
             "citation": "U.S. Geological Survey, ANSS Comprehensive Earthquake Catalog", "licence": "public domain", "source": USGS}
HAZARD = {"id": "gem_pga_475", "title": "Global Seismic Hazard Map 2023.1 (GEM)", "kind": "raster", "resolution": "about 5 km",
          "reference_date": "2023", "citation": "Johnson et al. (2023), GEM Global Seismic Hazard Map v2023.1, DOI 10.5281/zenodo.8409647",
          "licence": "CC BY-NC-SA 4.0", "source": "https://zenodo.org/records/8409647"}


def _get(url, timeout):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "GEIDA"}), timeout=timeout) as r:  # noqa: S310 (fixed public servers)
        return r.read()


def events(bbox, since, min_magnitude, log=print):
    """Earthquakes in bbox (lon/lat) from the year `since`, largest first: [{lon, lat, mag, depth, date, name, id}]."""
    w, s, e, n = bbox
    query = {"format": "csv", "eventtype": "earthquake", "starttime": f"{since}-01-01", "minmagnitude": min_magnitude,
             "minlatitude": round(max(s, -90), 3), "maxlatitude": round(min(n, 90), 3), "minlongitude": round(w, 3), "maxlongitude": round(e, 3),
             "orderby": "magnitude", "limit": LIMIT}
    path = Path(settings.DATA_DIR) / "cache" / "quakes" / f"{hashlib.sha1(json.dumps(query, sort_keys=True).encode()).hexdigest()[:20]}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with cache_lock(path):
        if not path.exists() or time.time() - path.stat().st_mtime > MAX_AGE:
            try:
                data = _get(f"{USGS}?{urllib.parse.urlencode(query)}", 90)
                if not data.startswith(b"time,"):
                    raise ValueError("not a list of earthquakes")
                part = part_path(path)
                part.write_bytes(data)
                part.replace(path)
            except (OSError, ValueError) as exc:
                if not path.exists():
                    raise DatasetUnavailable("The USGS earthquake catalogue couldn't be read. Try again in a few minutes.") from exc
                log("The USGS earthquake catalogue didn't answer: the copy read before is used.")
    rows = [{"lon": float(r["longitude"]), "lat": float(r["latitude"]), "mag": float(r["mag"]), "depth": float(r["depth"] or "nan"),
             "date": r["time"][:10], "name": r["place"] or "", "id": r["id"]}
            for r in csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))) if r["mag"]]
    if len(rows) >= LIMIT:
        log(f"The catalogue has more than {LIMIT:,} earthquakes here: only the largest are used.")
    return rows


def _hazard_file():
    import rasterio
    out = Path(settings.DATA_DIR) / "gem" / "pga_475_v2023_1.tif"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        with cache_lock(out):
            if not out.exists():
                part = part_path(out)
                try:
                    with zipfile.ZipFile(io.BytesIO(_get(GEM, 300))) as z, rasterio.MemoryFile(z.read(GEM_TIF)) as mem, mem.open() as src:
                        a = src.read(1, masked=True).astype("float32").filled(np.nan)
                        with rasterio.open(part, "w", driver="GTiff", width=src.width, height=src.height, count=1, dtype="float32", crs=src.crs,
                                           transform=src.transform, nodata=np.nan, tiled=True, compress="deflate") as dst:
                            dst.write(a, 1)
                    part.replace(out)
                except (OSError, ValueError, KeyError, zipfile.BadZipFile, rasterio.errors.RasterioError) as exc:
                    raise DatasetUnavailable("The GEM seismic hazard map couldn't be read. Try again in a few minutes.") from exc
                finally:
                    part.unlink(missing_ok=True)
    return out


def shaking(bbox):
    """The hazard map around bbox as a lon/lat Raster, in g. Coastal cells are filled from the nearest land cell."""
    import rasterio
    from rasterio.windows import Window
    from scipy.ndimage import distance_transform_edt

    from ..ops import grid as G
    with rasterio.open(_hazard_file()) as src:
        r0, c0 = src.index(bbox[0], bbox[3])
        r1, c1 = src.index(bbox[2], bbox[1])
        r0, c0, r1, c1 = max(r0 - 3, 0), max(c0 - 3, 0), min(r1 + 4, src.height), min(c1 + 4, src.width)
        win = Window(c0, r0, c1 - c0, r1 - r0)
        a, t = src.read(1, window=win), src.window_transform(win)
    empty = ~np.isfinite(a)
    if empty.any() and not empty.all():
        d, (i, j) = distance_transform_edt(empty, return_indices=True)
        a = np.where(d <= 2, a[i, j], np.nan).astype("float32")
    return G.Raster(a, t, "EPSG:4326", {})
