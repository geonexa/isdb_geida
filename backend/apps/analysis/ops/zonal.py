"""
Statistics of a raster inside polygons, for rasters of any size (exactextract).

Cells on a polygon's edge count by the share of them inside, so polygons smaller than a cell get values too. The raster
keeps its own grid and is read in blocks: memory use depends on MAX_CELLS, not on the size of the file. The polygons are
reprojected to the raster.

    with zonal.opened(path) as src:
        columns, rows = zonal.statistics(src, polygons, "EPSG:4326", ["mean", "sum"])
        columns, rows = zonal.class_areas(src, polygons, "EPSG:4326", {10: "Trees"})

On a latitude/longitude raster cells get smaller towards the poles: means, deviations and class areas are weighted by the
true cell area. Sums and counts are not (population per cell is added as it is).
"""
import math
import re
from contextlib import contextmanager

import numpy as np
import shapely

STATS = {"mean": "Mean", "min": "Minimum", "max": "Maximum", "sum": "Sum", "std": "Standard deviation",
         "median": "Median", "count": "Cells"}
DEFAULT_STATS = ["mean", "min", "max", "sum", "std", "count"]
MAX_CELLS = 10_000_000      # cells held in memory at once
MAX_CLASSES = 80
BATCHES = 40                # progress steps
A, E2 = 6378137.0, 0.00669437999014


class ZonalError(Exception):
    pass


@contextmanager
def opened(path):
    """The raster, north up. A rotated or south-up one is read through a virtual copy on a plain grid."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT
    with rasterio.open(path) as src:
        if src.crs is None:
            raise ZonalError("The raster has no coordinate system. Save it with one (for example EPSG:4326) and try again.")
        t = src.transform
        if t.b or t.d or t.e > 0 or t.a < 0:
            with WarpedVRT(src, crs=src.crs, resampling=Resampling.nearest) as vrt:
                yield vrt
        else:
            yield src


def _source(src, band):
    from exactextract.raster import RasterioRasterSource

    class Source(RasterioRasterSource):
        def nodata_value(self):
            v = self.ds.nodatavals[self.band_idx - 1]      # per band, and ignored when the cell type can't hold it
            if v is None or self.scaled:
                return None
            if self.isfloat:
                return v
            info = np.iinfo(self.ds.dtypes[self.band_idx - 1])
            return int(v) if float(v).is_integer() and info.min <= v <= info.max else None

    return Source(src, band, name="v")


def _transform(geoms, src_crs, dst_crs):
    from rasterio.crs import CRS
    from rasterio.warp import transform
    a, b = CRS.from_user_input(src_crs), CRS.from_user_input(dst_crs)
    if a == b:
        return geoms

    def move(xy):
        x, y = transform(a, b, xy[:, 0], xy[:, 1])
        return np.column_stack([x, y])
    out = []
    for g in geoms:
        if g is None:
            out.append(None)
            continue
        w, s, e, n = g.bounds                              # straight edges bend: keep points along them
        out.append(shapely.transform(shapely.segmentize(g, max(e - w, n - s, 1e-9) / 20), move))
    return out


def polygons_only(geoms):
    """Valid polygons, without Z; None where there is no polygon."""
    out = []
    for g in geoms:
        if g is None or g.is_empty:
            out.append(None)
            continue
        g = shapely.force_2d(g)
        if not g.is_valid:
            g = shapely.make_valid(g)
        parts = [p for p in shapely.get_parts(shapely.get_parts(g)) if p.geom_type == "Polygon" and p.area > 0]
        out.append(None if not parts else parts[0] if len(parts) == 1 else shapely.MultiPolygon(parts)
                   if shapely.MultiPolygon(parts).is_valid else shapely.union_all(parts))
    return out


def _prepare(src, polygons, crs):
    geoms = _transform(polygons_only(polygons), crs, src.crs)
    if not any(g is not None for g in geoms):
        raise ZonalError("The zones layer has no polygons. Choose a polygon layer.")
    return [g if g is not None and np.all(np.isfinite(g.bounds)) else None for g in geoms]


def coverage(src, polygons, crs):
    """(outside, partly): how many polygons lie fully and partly beyond the raster."""
    box = shapely.box(*src.bounds)
    geoms = [g for g in _prepare(src, polygons, crs) if g is not None]
    outside = sum(not g.intersects(box) for g in geoms)
    tol = abs(src.transform.a) / 1000
    return outside, sum(not box.buffer(tol).covers(g) for g in geoms) - outside


def _run(src, band, geoms, ops, progress):
    """One dict of results per polygon (empty where there is no polygon)."""
    from exactextract import exact_extract
    source, out = _source(src, band), [{} for _ in geoms]
    todo = [i for i, g in enumerate(geoms) if g is not None]
    size = max(1, math.ceil(len(todo) / BATCHES))
    for k in range(0, len(todo), size):
        part = todo[k:k + size]
        feats = [{"type": "Feature", "properties": {"i": i}, "geometry": shapely.geometry.mapping(geoms[i])} for i in part]
        for f in exact_extract(source, feats, ops, include_cols=["i"], max_cells_in_memory=MAX_CELLS):
            p = dict(f["properties"])
            out[p.pop("i")] = p
        if progress:
            progress(min(k + size, len(todo)) / len(todo))
    return out


def _number(v):
    if v is None or np.ma.is_masked(v):
        return None
    v = float(v)
    return v if math.isfinite(v) else None


def band_prefix(src, bands, band):
    return "" if len(bands) == 1 else f"b{band}_"


def statistics(src, polygons, crs, stats=None, percentiles=(), bands=(1,), progress=None):
    """
    (columns, rows): columns [{key, label}], and one {key: value} per polygon. Without any cell with data inside, a
    polygon has count 0 and no other value. Percentiles are whole numbers from 1 to 99.
    """
    stats = list(stats or DEFAULT_STATS)
    if unknown := [s for s in stats if s not in STATS]:
        raise ZonalError(f"Unknown statistic: {', '.join(unknown)}.")
    _check_bands(src, bands)
    geoms = _prepare(src, polygons, crs)
    w = "(coverage_weight=area_spherical_m2)" if src.crs.is_geographic else ""
    ops = {"mean": f"mean=mean{w}", "min": "min=min", "max": "max=max", "sum": "sum=sum", "std": f"std=stdev{w}",
           "median": "median=median"}
    ask = [ops[s] for s in stats if s != "count"] + [f"p=quantile(q={q / 100:g})" for q in percentiles]
    names = [(s, STATS[s]) for s in stats] + [(f"p_{q}", f"Percentile {q}") for q in percentiles]   # p_90, as exactextract names it
    columns, rows = [], [{} for _ in geoms]
    for n, band in enumerate(bands):
        pre = band_prefix(src, bands, band)
        label = f"Band {band}{f' ({src.descriptions[band - 1]})' if src.descriptions[band - 1] else ''}: " if pre else ""
        columns += [{"key": f"{pre}{k}", "label": f"{label}{t}", "stat": k} for k, t in names]
        step = (lambda f, n=n: progress((n + f) / len(bands))) if progress else None
        for row, got in zip(rows, _run(src, band, geoms, ["count=count", *ask], step)):
            count = _number(got.get("count")) or 0.0
            for k, _ in names:
                row[f"{pre}{k}"] = count if k == "count" else _number(got.get(k)) if count else None
    return columns, rows


def _check_bands(src, bands):
    bad = [b for b in bands if not 1 <= b <= src.count]
    if bad or not bands:
        raise ZonalError(f"The raster has {src.count} band{'s' if src.count != 1 else ''}; "
                         f"band {', '.join(map(str, bad)) or '?'} doesn't exist.")


def _ellipsoid_factor(lat):
    """True (WGS 84) cell area over the area on exactextract's sphere, at a latitude."""
    s = 1 - E2 * math.sin(math.radians(lat)) ** 2
    return (A * (1 - E2) / s ** 1.5) * (A / math.sqrt(s)) / SPHERE_R ** 2


SPHERE_R = 6378137.0


def area_factor(src, geom):
    """km² per unit of cell weight inside `geom` (weights: m² on the sphere for lon/lat rasters, else cells)."""
    if src.crs.is_geographic:
        return _ellipsoid_factor(geom.centroid.y) / 1e6
    cell = abs(src.transform.a * src.transform.e)
    true = _transform([geom], src.crs, "EPSG:6933")[0].area    # equal-area
    return cell * (true / geom.area) / 1e6


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")[:40] or "class"


def class_areas(src, polygons, crs, labels=None, band=1, progress=None):
    """
    (columns, rows) for a raster of classes: the main class, and for every class its area (km²) and its share of the
    polygon's cells with data (%).
    """
    _check_bands(src, [band])
    geoms = _prepare(src, polygons, crs)
    w = "(coverage_weight=area_spherical_m2)" if src.crs.is_geographic else ""
    got = _run(src, band, geoms, ["classes=unique", f"share=frac{w}", f"weight=count{w}"], progress)
    found = {}
    per = []
    for g, r in zip(geoms, got):
        vals = {}
        if g is not None and (_number(r.get("weight")) or 0) > 0:
            k = area_factor(src, g) * float(r["weight"])
            for v, share in zip(np.ma.asarray(r["classes"]).tolist(), np.asarray(r["share"], float).tolist()):
                if v is not None and share > 0:
                    vals[v] = (share * k, share * 100)
                    found[v] = found.get(v, 0) + share * k
        per.append(vals)
        if len(found) > MAX_CLASSES:
            raise ZonalError(f"The raster has more than {MAX_CLASSES} different values, so it doesn't look like classes. "
                             "Choose measured values instead.")
    labels = {float(k): v for k, v in (labels or {}).items()}
    order, used, columns = sorted(found, key=lambda v: -found[v]), set(), [{"key": "main_class", "label": "Main class", "stat": "class"}]
    keys = {}
    for v in order:
        name = labels.get(float(v)) or f"Class {v:g}"
        k = slug(name)
        while k in used:
            k += "_2"
        used.add(k)
        keys[v] = (k, name)
        columns += [{"key": f"{k}_km2", "label": f"{name} (km²)", "stat": "area", "value": v},
                    {"key": f"{k}_pct", "label": f"{name} (%)", "stat": "share", "value": v}]
    rows = []
    for vals in per:
        row = {"main_class": keys[max(vals, key=lambda v: vals[v][0])][1] if vals else None}
        for v in order:
            km2, pct = vals.get(v, (0.0, 0.0) if vals else (None, None))
            row[f"{keys[v][0]}_km2"], row[f"{keys[v][0]}_pct"] = km2, pct
        rows.append(row)
    return columns, rows
