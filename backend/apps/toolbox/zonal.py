"""
Zonal statistics by polygon (tool `geida_zonal_statistics`): finds the raster and the polygons a run asks for, runs
apps/analysis/ops/zonal.py and writes the polygons with their statistics and a table.

Unlike the other tools it doesn't prepare its raster first (no cutting, no reprojecting): project results and uploads are
read where they are, Data Catalog layers straight from their source under the polygons.
"""
import csv
import re
from pathlib import Path

import numpy as np

from .inputs import InputError, prepare

MAX_REMOTE_CELLS = 1_500_000_000    # above this a catalogue layer is read coarser first (as analyses do)
RAMP = ["#EDF8FB", "#B2E2E2", "#66C2A4", "#2CA25F", "#006D2C"]
OTHER = ["#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#1f78b4", "#fb9a99", "#cab2d6"]
TABLE_FIELDS = 6                    # columns of the polygons kept in the table, before the statistics


def _bands(text, count):
    text = str(text or "1").strip().lower()
    if text == "all":
        return list(range(1, count + 1))
    try:
        bands = [int(x) for x in re.split(r"[,;\s]+", text) if x]
    except ValueError:
        raise InputError("Bands: enter numbers such as 1 or 1,2,3, or \"all\".") from None
    return list(dict.fromkeys(bands)) or [1]


def _percentiles(text):
    try:
        qs = [int(x) for x in re.split(r"[,;\s]+", str(text or "").strip()) if x]
    except ValueError:
        qs = [0]
    if any(not 1 <= q <= 99 for q in qs):
        raise InputError("Percentiles: enter whole numbers from 1 to 99, such as 10,90.")
    return list(dict.fromkeys(qs))


def _catalog_classes(ds):
    """{value: (label, colour)} of a catalogue layer of classes, where known."""
    from apps.analysis.data import land, people
    from apps.analysis.ops.landcover import WORLDCOVER
    if ds.id == "landcover":
        return dict(WORLDCOVER)
    if ds.id == "lulc_annual":
        return dict(land.LULC_CLASSES)
    if ds.id == "ghsl_smod":
        return {k: v[:2] for k, v in people.SMOD_CLASSES.items()}
    if ds.id == "hansen_lossyear":
        return {0: ("No loss", "#D9D9D9"), **{y: (f"Loss in {2000 + y}", None) for y in range(1, 40)}}
    return {}


class Raster:
    """What to read, and how to read its values."""

    def __init__(self, path, title, classes=None, categorical=False, note=""):
        self.path, self.title, self.classes, self.note = str(path), title, classes or {}, note
        self.categorical = categorical or bool(classes)


def _spec_classes(spec):
    if not spec or spec.get("type") != "classes":
        return {}
    return {i["value"]: (i.get("label") or f"{i['value']:g}", i.get("color")) for i in spec["items"] if i.get("value") is not None}


def find_raster(ref, project, bbox, area_deg2, work, say):
    """The raster behind an input reference (see inputs.py), without copying it where possible."""
    from apps.analysis.data import DATASETS
    from apps.analysis.data.base import DatasetUnavailable
    from apps.analysis.data.cog import CatalogRaster, _bbox_polygon
    from apps.analysis.models import ModuleRun
    from .models import ToolRun, ToolUpload
    kind = ref.get("kind")
    if kind == "run":
        r = ModuleRun.objects.filter(pk=ref.get("run"), project=project, status="done").first()
        o = next((o for o in (r.outputs if r else []) if o.get("name") == ref.get("output") and o.get("data_file")), None)
        if o is None or not (r.workdir / o["data_file"]).exists():
            raise InputError("That analysis result no longer exists.")
        return Raster(r.workdir / o["data_file"], o.get("title") or o["name"], _spec_classes(o.get("legend_spec")))
    if kind == "tool":
        t = ToolRun.objects.filter(pk=ref.get("run"), project=project, status="done").first()
        o = next((o for o in (t.outputs if t else []) if o.get("name") == ref.get("output") and o.get("kind") == "raster"), None)
        if o is None or not (t.workdir / o["file"]).exists():
            raise InputError("That Toolbox result no longer exists.")
        return Raster(t.workdir / o["file"], t.name, _spec_classes(o.get("legend_spec")))
    if kind == "upload":
        u = ToolUpload.objects.filter(pk=ref.get("id"), project=project, kind="raster").first()
        if u is None or not u.path.exists():
            raise InputError("That upload no longer exists.")
        return Raster(u.path, u.name, categorical=_has_colour_table(u.path))
    if kind == "catalog":
        ds = DATASETS.get(ref.get("id"))
        if ds is None or ds.kind != "raster":
            raise InputError("That Data Catalog layer isn't available.")
        try:
            if not isinstance(ds, CatalogRaster):
                return Raster(ds.fetch(bbox, project.country_iso3, log=say), ds.title)
            classes, note = _catalog_classes(ds), ds.coarse_note(bbox, project.country_iso3)
            cells = area_deg2 * (111_320 / ds.scale_m) ** 2
            path = period = None
            if cells <= MAX_REMOTE_CELLS:
                path, period = ds.native(bbox, project.country_iso3, ref.get("year"), Path(work) / "raster.vrt", log=say)
            if path is None:
                path, period = ds.clip(_bbox_polygon(bbox), project.country_iso3, ref.get("year"), log=say)
                if cells > MAX_REMOTE_CELLS:
                    note = f"{note} The polygons cover a very large area, so the layer was read at a coarser resolution.".strip()
            return Raster(path, f"{ds.title}{f' {period}' if period else ''}", classes, ds.categorical, note)
        except DatasetUnavailable as exc:
            raise InputError(str(exc)) from None
    raise InputError("Choose a raster layer.")


def _has_colour_table(path):
    import rasterio
    try:
        with rasterio.open(path) as d:
            d.colormap(1)
            return True
    except (ValueError, rasterio.errors.RasterioError):
        return False


def _read_zones(path):
    """(shapely geometries, attribute rows, attribute names) of a prepared GeoPackage."""
    import shapely
    from osgeo import ogr
    from .runner import FID_NAMES
    ds = ogr.Open(str(path))
    lyr = ds.GetLayer(0)
    defn = lyr.GetLayerDefn()
    names = [defn.GetFieldDefn(i).GetName() for i in range(defn.GetFieldCount())]
    names = [n for n in names if n.lower() not in FID_NAMES]
    geoms, rows = [], []
    for f in lyr:
        g = f.GetGeometryRef()
        geoms.append(shapely.from_wkb(bytes(g.ExportToWkb())) if g is not None else None)
        rows.append({n: f.GetField(n) for n in names})
    ds = None
    return geoms, rows, names


def _write(zones, out, columns, rows):
    """The prepared polygons with the statistics as new fields."""
    from osgeo import gdal, ogr
    gdal.VectorTranslate(str(out), str(zones), format="GPKG", layerName="zones", geometryType="GEOMETRY")
    ds = ogr.Open(str(out), 1)
    lyr = ds.GetLayer(0)
    for c in columns:
        lyr.CreateField(ogr.FieldDefn(c["field"], ogr.OFTString if c["stat"] == "class" else ogr.OFTReal))
    lyr.StartTransaction()
    for feat, row in zip(list(lyr), rows):
        for c in columns:
            v = row[c["key"]]
            if v is not None:
                feat.SetField(c["field"], v)
        lyr.SetFeature(feat)
    lyr.CommitTransaction()
    ds = None


def _fmt(v):
    return f"{v:,.4g}" if abs(v) < 1000 else f"{v:,.0f}"


def style(columns, rows, classes):
    """Colours by the first statistic: five classes with as many polygons each, or one colour per main class."""
    base = {"color": "#C9CDD2", "outline": "#3A4A50", "shape": "polygon", "opacity": 0.75, "width": 1, "radius": 5}
    first = columns[0]
    if first["stat"] == "class":
        seen = [r[first["key"]] for r in rows if r[first["key"]] is not None]
        names = sorted(set(seen), key=lambda n: (-seen.count(n), n))
        known = {label: color for label, color in classes.values()}
        return {**base, "property": first["field"], "classes": [
            {"value": n, "label": n, "color": known.get(n) or OTHER[i % len(OTHER)]} for i, n in enumerate(names)]}
    vals = np.array([r[first["key"]] for r in rows if r[first["key"]] is not None], float)
    if not vals.size:
        return base
    lows = np.unique(np.quantile(vals, [0, .2, .4, .6, .8])) if np.unique(vals).size > 5 else np.unique(vals)
    pick = np.linspace(0, len(RAMP) - 1, len(lows)).round().astype(int) if len(lows) > 1 else [3]
    ends = [*lows[1:], vals.max()]
    return {**base, "property": first["field"], "steps": [
        {"from": float(lo), "color": RAMP[k], "label": _fmt(lo) if np.unique(vals).size <= 5 else f"{_fmt(lo)} to {_fmt(hi)}"}
        for lo, hi, k in zip(lows, ends, pick)]}


def run_tool(run, work, say, progress):
    """
    Runs the tool. Returns {"produced": [(name, file, kind)], "style", "report", "columns"} for runner.execute.
    """
    from apps.analysis.ops import zonal as Z
    project, params = run.project, run.params or {}
    say("Preparing the zones")
    zones = Path(work) / prepare(run.inputs.get("zones"), project, work, "zones", log=say, epsg=4326)
    if zones.suffix != ".gpkg":
        raise InputError("The zones layer has no polygons. Choose a polygon layer.")
    geoms, attrs, names = _read_zones(zones)
    polys = Z.polygons_only(geoms)
    boxes = np.array([g.bounds for g in polys if g is not None])
    if not len(boxes):
        raise InputError("The zones layer has no polygons. Choose a polygon layer.")
    bbox = (*boxes[:, :2].min(axis=0).tolist(), *boxes[:, 2:].max(axis=0).tolist())
    # Area in square degrees of latitude, enough to tell how many cells will be read.
    area = sum(g.area * np.cos(np.radians(g.centroid.y)) for g in polys if g is not None)
    raster = find_raster(run.inputs.get("input") or {}, project, bbox, area, work, say)
    mode = params.get("values") or "auto"
    as_classes = mode == "classes" or (mode == "auto" and raster.categorical)
    say(f"{raster.title}: {'area per class' if as_classes else 'statistics'} for {len(geoms):,} polygon{'s' if len(geoms) != 1 else ''}")
    from osgeo import gdal
    from apps.analysis.data.cog import GDAL_REMOTE
    try:
        with gdal.config_options(GDAL_REMOTE), Z.opened(raster.path) as src:
            bands = _bands(params.get("bands"), src.count)
            outside, partly = Z.coverage(src, geoms, "EPSG:4326")
            if outside == len(boxes):
                raise InputError("The raster and the polygons don't overlap.")
            if as_classes:
                if len(bands) > 1:
                    raise InputError("Class areas are worked out for one band: enter one band number.")
                columns, rows = Z.class_areas(src, geoms, "EPSG:4326", {k: v[0] for k, v in raster.classes.items()},
                                              bands[0], progress)
            else:
                wanted = params.get("stats") or Z.DEFAULT_STATS
                wanted = wanted if isinstance(wanted, list) else [s.strip() for s in str(wanted).split(",") if s.strip()]
                columns, rows = Z.statistics(src, geoms, "EPSG:4326", wanted, _percentiles(params.get("percentiles")), bands, progress)
            if not any(any(isinstance(v, (int, float)) and v for v in r.values()) or r.get("main_class") for r in rows):
                raise InputError("The raster has no data inside the polygons.")
            cell = abs(src.transform.a)
            grid = f"{cell:g}{'°' if src.crs.is_geographic else ' m'} cells"
    except Z.ZonalError as exc:
        raise InputError(str(exc)) from None
    # New field names must not clash with the polygons' own.
    used = {n.lower() for n in names} | {"fid", "geom"}
    for c in columns:
        c["field"] = c["key"]
        while c["field"].lower() in used:
            c["field"] = f"z_{c['field']}"
        used.add(c["field"].lower())
    _write(zones, Path(work) / "out_output.gpkg", columns, rows)
    keep = names[:TABLE_FIELDS]
    with open(Path(work) / "out_table.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["zone", *keep, *[c["field"] for c in columns]])
        for i, (a, r) in enumerate(zip(attrs, rows), start=1):
            w.writerow([i, *["" if a[n] is None else a[n] for n in keep],
                        *["" if r[c["key"]] is None else f"{r[c['key']]:.7g}" if isinstance(r[c["key"]], float) else r[c["key"]]
                          for c in columns]])
    empty = sum(all(r[c["key"]] is None for c in columns if c["stat"] != "count") for r in rows)
    report = {"Raster": raster.title, "Grid": grid, "Polygons": len(geoms)}
    if outside:
        report["Polygons outside the raster"] = outside
    if partly:
        report["Polygons partly outside the raster"] = partly
    if empty:
        report["Polygons without data"] = empty
    report["Method"] = "Cells on a polygon's edge count by the share of them inside (exactextract)."
    if raster.note:
        report["Note"] = raster.note
    return {"produced": [("output", "out_output.gpkg", "vector"), ("table", "out_table.csv", "table")], "report": report,
            "style": style(columns, rows, raster.classes), "wide": bbox[2] - bbox[0] > 12}
