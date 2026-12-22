"""
Water depths over time from FAO WaPOR v3 level 1: rainfall, evapotranspiration and its parts, and reference
evapotranspiration as totals in mm per dekad, month, season or year.

    steps = make_steps("AETI", "M", "2020-01", "2026-10")     # what to read for each time step
    for i, arrays, grids in read_steps(ctx, {"AETI": steps}, bbox): ...
    weigh(geojson, grid)  /  mean_of(array, weights)           # area means, exact at borders and on small sites
"""
import calendar
import csv
import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from ..core.errors import AnalysisError
from ..data import wapor
from . import grid as G

MAX_READS = 420              # files read in one run
CHUNK_READS = 24             # read together, then dropped: long series never sit in memory
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

NAMES = {"PCP": "Precipitation", "AETI": "Actual evapotranspiration and interception", "T": "Transpiration",
         "E": "Evaporation", "I": "Interception", "RET": "Reference evapotranspiration", "GBWP": "Gross biomass water productivity", "NBWP": "Net biomass water productivity"}
MONTHLY = {"PCP", "AETI", "RET"}                        # the others are added up from dekads
PIXEL_DEG = {"PCP": 0.05, "RET": 0.3}                    # else about 0.003 (300 m)
RESOLUTION = {"PCP": "about 5 km", "RET": "about 30 km"}
STEP = {"D": ("dekad", "Dekad"), "M": ("month", "Month"), "S": ("season", "Season"), "A": ("year", "Year")}

BLUES = ["#FFFFD9", "#C7E9B4", "#7FCDBB", "#41B6C4", "#1D91C0", "#225EA8", "#0C2C84"]


@dataclass
class Step:
    label: str
    time: float             # decimal year of its middle
    reads: list             # [(mapset, period, factor to mm)]
    year: int               # the year (a season's first)
    month: int = 0          # 1-12 for a monthly step


# Time steps ------------------------------------------------------------------------------------------------
def _month_reads(product, month, have):
    """The files that add up to one month, or None when FAO hasn't published all of them."""
    if product in MONTHLY:
        return [(f"L1-{product}-M", month, 1.0)] if month in have else None
    y, m = int(month[:4]), int(month[5:7])
    days = (10, 10, calendar.monthrange(y, m)[1] - 20)
    codes = [f"{month}-D{d}" for d in (1, 2, 3)]
    return [(f"L1-{product}-D", c, float(n)) for c, n in zip(codes, days)] if all(c in have for c in codes) else None


def _months(first, last):
    a, b = (int(v[:4]) * 12 + int(v[5:7]) - 1 for v in (first, last))
    return [f"{n // 12}-{n % 12 + 1:02d}" for n in range(a, b + 1)]


def season_name(first, last):
    return f"{MONTHS[first - 1]}–{MONTHS[last - 1]}" if first != last else MONTHS[first - 1]


def make_steps(product, step, start, end, season=(1, 12)):
    """The time steps between start and end ("YYYY-MM"; years for S and A) that are published in full."""
    if end < start:
        start, end = end, start
    mapset = f"L1-{product}-{'A' if step == 'A' else 'D' if step == 'D' or product not in MONTHLY else 'M'}"
    have = set(wapor.periods(mapset))
    if not have:
        raise AnalysisError("FAO's list of WaPOR data couldn't be loaded. Try again in a few minutes.")
    out = []
    if step == "A":
        out = [Step(str(y), y + 0.5, [(mapset, str(y), 1.0)], y) for y in range(int(start[:4]), int(end[:4]) + 1) if str(y) in have]
    elif step == "S":
        a, b = season
        n = (b - a) % 12 + 1
        for y in range(int(start[:4]), int(end[:4]) + 1):
            k = y * 12 + a - 1
            months = [f"{i // 12}-{i % 12 + 1:02d}" for i in range(k, k + n)]
            reads = [_month_reads(product, m, have) for m in months]
            if all(reads):
                crosses = months[-1][:4] != str(y)
                out.append(Step(f"{y}/{(y + 1) % 100:02d}" if crosses else str(y), (k + n / 2) / 12, [r for g in reads for r in g], y))
    else:
        for m in _months(start, end):
            y, mo = int(m[:4]), int(m[5:7])
            if step == "M":
                reads = _month_reads(product, m, have)
                if reads:
                    out.append(Step(m, y + (mo - 0.5) / 12, reads, y, mo))
            else:
                for d, days in zip((1, 2, 3), (10, 10, calendar.monthrange(y, mo)[1] - 20)):
                    if f"{m}-D{d}" in have:
                        out.append(Step(f"{m} D{d}", y + (mo - 1) / 12 + (d - 0.5) / 36, [(mapset, f"{m}-D{d}", float(days))], y))
    if not out:
        raise AnalysisError(f"There is no complete {STEP[step][0]} of data between {start} and {end}. Choose a longer period.")
    return out


def check_size(*lists):
    n = sum(len(s.reads) for steps in lists for s in steps)
    if n > MAX_READS:
        raise AnalysisError(f"These settings need {n:,} WaPOR files; one run can read {MAX_READS}. "
                            "Choose a shorter period, or a longer time step.")


def settings(ctx):
    """(step, start, end, season) from the usual parameters."""
    step = ctx.params.get("step") or "A"
    start, end = sorted((ctx.period("start"), ctx.period("end")))
    return step, start, end, (int(ctx.params.get("season_from") or 1), int(ctx.params.get("season_to") or 12))


# Reading ---------------------------------------------------------------------------------------------------
def area_bbox(ctx, product):
    """The area's bbox plus a pixel of the product, so border pixels are always read."""
    pad = PIXEL_DEG.get(product, 0.003)
    w, s, e, n = ctx.bbox()
    return w - pad, s - pad, e + pad, n + pad


def read_steps(ctx, wanted, lo=5, hi=75):
    """
    Yields (index, {product: mm array or None}, {product: G.Grid}) for steps that line up across products.
    A step is None when one of its files can't be read; pixels missing in any of its files are NaN.
    """
    products = list(wanted)
    count = len(wanted[products[0]])
    boxes = {p: area_bbox(ctx, p) for p in products}
    grids, missing, got = {}, [], 0
    per = max(1, CHUNK_READS // max(1, sum(len(wanted[p][0].reads) for p in products)))
    with ThreadPoolExecutor(max_workers=8) as pool:
        for first in range(0, count, per):
            idx = range(first, min(first + per, count))
            jobs = {(i, p): [pool.submit(wapor.read_window, m, period, boxes[p]) for m, period, _ in wanted[p][i].reads]
                    for i in idx for p in products}
            for i in idx:
                arrays = {}
                for p in products:
                    parts = [f.result() for f in jobs[i, p]]
                    if any(r is None for r in parts):
                        arrays[p] = None
                        missing.append(wanted[p][i].label)
                        continue
                    if p not in grids:
                        a, t, crs = parts[0]
                        grids[p] = G.Grid(crs, t, a.shape)
                    arrays[p] = sum(r[0] * f for r, (_, _, f) in zip(parts, wanted[p][i].reads))
                    got += 1
                yield i, arrays, grids
            ctx.progress(lo + (hi - lo) * (idx[-1] + 1) / count)
    if missing:
        ctx.log(f"Left out, files couldn't be read: {', '.join(sorted(set(missing))[:12])}")
    if not got:
        raise AnalysisError("FAO's WaPOR files couldn't be read. Try again later.")


def record(ctx, product, steps):
    mapset = steps[0].reads[0][0]
    first, last = steps[0].reads[0][1], steps[-1].reads[-1][1]
    ctx.record_dataset(f"wapor:{mapset}", {
        "id": f"wapor_{mapset}", "title": f"{NAMES.get(product, product)} (FAO WaPOR v3 L1)", "citation": "FAO WaPOR v3, level 1, FAO 2024, CC BY 4.0",
        "resolution": RESOLUTION.get(product, "300 m"), "reference_date": first if first == last else f"{first} to {last}", "licence": "CC BY 4.0"})


# Area means ------------------------------------------------------------------------------------------------
def weigh(geojson, grid, keep=None):
    """
    (rows, cols, km² of each pixel inside the polygon) on a lon/lat grid. Pixels on the border count for the part
    inside, so sites smaller than a pixel and coarse data are measured correctly. keep: pixels to use (bool array).
    """
    from shapely.geometry import shape
    w, s, e, n = shape(geojson).bounds
    t, (rows, cols) = grid.transform, grid.shape
    c0, c1 = max(0, int((w - t.c) / t.a)), min(cols, int((e - t.c) / t.a) + 1)
    r0, r1 = max(0, int((n - t.f) / t.e)), min(rows, int((s - t.f) / t.e) + 1)
    if c1 <= c0 or r1 <= r0:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    sub = G.Grid(grid.crs, t * t.translation(c0, r0), (r1 - r0, c1 - c0))
    size = sub.shape[0] * sub.shape[1]
    cov = sub.coverage(geojson, factor=max(1, min(50 if size <= 2500 else 16, int(math.sqrt(3e7 / size)))))
    if keep is not None:
        cov = cov * keep[r0:r1, c0:c1]
    r, c = np.nonzero(cov)
    lat = t.f + (r + r0 + 0.5) * t.e
    km2 = cov[r, c] * abs(t.a * t.e) * 111.195 ** 2 * np.cos(np.radians(lat))
    return r + r0, c + c0, km2


def mean_of(arr, w):
    """Area-weighted mean of the pixels with data, or None."""
    r, c, km2 = w
    v = arr[r, c]
    ok = np.isfinite(v)
    total = float(km2[ok].sum())
    return float((v[ok] * km2[ok]).sum() / total) if total > 0 else None


def places(ctx, level=None):
    """[(name, geojson)]: the area of influence first, then its administrative units."""
    return [("Area of influence", ctx.area_geojson)] + [(name, gj) for _, _, name, gj in ctx.zones(level)]


def onto(arr, src, dst):
    """arr (on grid src) at the pixel centres of dst, both lon/lat: coarse data next to 300 m data."""
    rows, cols = dst.shape
    lon = dst.transform.c + (np.arange(cols) + 0.5) * dst.transform.a
    lat = dst.transform.f + (np.arange(rows) + 0.5) * dst.transform.e
    c = np.floor((lon - src.transform.c) / src.transform.a).astype(int)
    r = np.floor((lat - src.transform.f) / src.transform.e).astype(int)
    out = np.asarray(arr, "float32")[np.clip(r, 0, src.shape[0] - 1)][:, np.clip(c, 0, src.shape[1] - 1)].copy()
    out[(r < 0) | (r >= src.shape[0])] = np.nan
    out[:, (c < 0) | (c >= src.shape[1])] = np.nan
    return out


def cropland(ctx, grid):
    """True where ESA WorldCover maps cropland at the centre of a (300 m, lon/lat) pixel."""
    ctx.set_grid(grid)
    return ctx.raster("landcover").data == 40


def map_raster(ctx, arr, grid):
    """
    A result (lon/lat, or MODIS' own grid) on the area's UTM grid, for add_raster. Pixels keep their values (nearest); the grid is fine
    enough for the map to follow the border of the area, also where the data's pixels are large.
    """
    area = ctx.area.transform(ctx.epsg, clone=True)
    w, s, e, n = area.extent
    from rasterio.crs import CRS
    own = abs(grid.transform.a) * (111_195 if CRS.from_user_input(grid.crs).is_geographic else 1)
    res = max(10.0, min(300.0, own, max(e - w, n - s) / 60))
    res = max(res, math.sqrt((e - w) * (n - s) / 2.5e7))
    from affine import Affine
    g = G.Grid(f"EPSG:{ctx.epsg}", Affine(res, 0, w, 0, -res, n), (max(1, math.ceil((n - s) / res)), max(1, math.ceil((e - w) / res))))
    out = G.reproject(G.Raster(np.asarray(arr, "float32"), grid.transform, grid.crs), g, "nearest")
    out.info = {**out.info, "resolution_m": min((30, 250, 300, 1000, 5000, 30000), key=lambda r: abs(math.log(own / r)))}
    return out


# Numbers ---------------------------------------------------------------------------------------------------
def mm(v):
    return None if v is None or not math.isfinite(v) else round(v, 1) if abs(v) < 100 else round(v)


def mcm(mm_, km2):
    """Million m³ of a depth over an area (1 mm on 1 km² = 1,000 m³)."""
    v = mm_ * km2 / 1000
    return round(v, 3) if v < 1 else round(v, 1) if v < 1000 else round(v)


def write_csv(ctx, name, title, header, rows):
    path = ctx.path(name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    ctx.add_file("csv", title, path)


# Precipitation and evapotranspiration: one water depth, monthly, annual or as an annual average -------------
def depth_report(ctx, product, palette=BLUES, words="fell"):
    """
    Figures, chart, tables, maps and CSV of one WaPOR product for the "step" parameter: M (each month of "year"),
    A (the total of "year") or AVG (the mean of the yearly totals "start" to "end").
    Returns (text for the summary, first year, last year).
    """
    from ..render import legend as L
    mode = ctx.params.get("step") or "A"
    first, last = sorted((ctx.period("start"), ctx.period("end"))) if mode == "AVG" else [ctx.period("year")[:4]] * 2
    steps = make_steps(product, "M", f"{first}-01", f"{first}-12") if mode == "M" else make_steps(product, "A", first, last)
    record(ctx, product, steps)
    count = len(steps) if mode == "AVG" else 1       # the sum is divided by this
    title, low = NAMES[product], NAMES[product][0].lower() + NAMES[product][1:]

    where = places(ctx, int(ctx.params.get("zone_level") or 2))
    series, weights, grid, total, maps = [[] for _ in where], None, None, None, []
    for i, arrays, grids in read_steps(ctx, {product: steps}):
        a = arrays[product]
        if a is None:
            # A total without one of its months would be too low, and nothing would show it.
            raise AnalysisError(f"FAO's file for {steps[i].label} couldn't be read. Try again in a few minutes.")
        if weights is None:
            grid = grids[product]
            weights = [weigh(g, grid) for _, g in where]
        for s, w in zip(series, weights):
            s.append(mean_of(a, w))
        total = a if total is None else total + a
        if mode == "M":
            maps.append((steps[i].label, a))
    vals = series[0]
    if all(v is None for v in vals):
        raise AnalysisError(f"WaPOR has no {low} values inside the area for this period.")
    km2 = [float(w[2].sum()) for w in weights]
    whole = [sum(v for v in s if v is not None) / count if any(v is not None for v in s) else None for s in series]
    # The running year has only part of its months.
    month = steps[-1].month if mode == "M" else 12
    span = f"{first} to {last}" if count > 1 else first if month == 12 else f"January{f' to {calendar.month_name[month]}' if month > 1 else ''} {first}"
    name_ = f"Annual average {low}" if count > 1 else title
    total = total / count

    # Figures, chart and tables ------------------------------------------------------------------------------------
    ctx.add_metric("total", "Average per year" if count > 1 else f"{title}, {span}", mm(whole[0]), "mm", note=span if count > 1 else "total depth over the area")
    ctx.add_metric("volume", "Volume per year" if count > 1 else "Volume", mcm(whole[0], km2[0]), "million m³", note="over the whole area")
    text = f"{mm(whole[0]):,} mm {words} " + (f"per year on average ({span})" if count > 1 else f"in {span}") + f", about {mcm(whole[0], km2[0]):,} million m³ over the area."
    if len(steps) > 1:
        one, One = STEP["M" if mode == "M" else "A"]
        known = [(s.label, v) for s, v in zip(steps, vals) if v is not None]
        high, least = max(known, key=lambda k: k[1]), min(known, key=lambda k: k[1])
        ctx.add_metric("highest", f"Highest {one}", mm(high[1]), "mm", note=high[0])
        ctx.add_metric("lowest", f"Lowest {one}", mm(least[1]), "mm", note=least[0])
        text += f" The highest {one} was {high[0]} with {mm(high[1])} mm, the lowest {least[0]} with {mm(least[1])} mm."
        ctx.add_chart("series", f"{title} per {one}, {span}", [{"name": "Area of influence", "points": [[s.label, mm(v)] for s, v in zip(steps, vals)]}],
                      x_label=One, y_label=title, unit="mm", kind="bar")
        ctx.add_table("values", f"{title} per {one}, {span}", [
            {"key": "period", "label": One}, {"key": "mm", "label": "Depth", "unit": "mm"}, {"key": "mcm", "label": "Volume", "unit": "million m³"}],
            [{"period": s.label, "mm": mm(v), "mcm": mcm(v, km2[0]) if v is not None else None} for s, v in zip(steps, vals)])
    rows = [{"unit": name, "mm": mm(t), "mcm": mcm(t, a) if t is not None else None, "km2": round(a, 1)}
            for (name, _), t, a in list(zip(where, whole, km2))[1:]]
    rows.sort(key=lambda r: -(r["mm"] or 0))
    ctx.add_table("per_zone", f"{name_} per administrative unit, {span}", [
        {"key": "unit", "label": "Unit"}, {"key": "mm", "label": "Depth", "unit": "mm"}, {"key": "mcm", "label": "Volume", "unit": "million m³"},
        {"key": "km2", "label": "Area", "unit": "km²"}], rows)

    # Maps: the total, and one per month on a common scale ------------------------------------------------------------
    main = map_raster(ctx, total, grid)
    ctx.add_raster("total_map", f"{name_}, {span}", main, legend=L.ramp(main.data, palette, "mm"), unit="mm")
    if len(maps) > 1:
        legend = L.ramp(np.concatenate([a[np.isfinite(a)] for _, a in maps]), palette, "mm")
        for k, (label, a) in enumerate(maps, start=1):
            ctx.add_raster(f"map_{k}", f"{title}, {label}", map_raster(ctx, a, grid), legend=legend, unit="mm")
    write_csv(ctx, f"{product.lower()}_{first}{f'_{last}' if count > 1 else ''}.csv", "All values, per administrative unit (CSV)", ["place", "period", "mm", "million_m3"],
                    [[name, st.label, "" if v is None else round(v, 2), "" if v is None else round(v * a / 1000, 4)]
                     for (name, _), s, a in zip(where, series, km2) for st, v in zip(steps, s)])
    ctx.progress(75)
    return text, first, last
