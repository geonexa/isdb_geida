"""Rainfed and irrigated cropland per year, and its change (ESA CCI / C3S land cover, 300 m, 1992 to 2020)."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from apps.analysis.core.errors import AnalysisError
from apps.analysis.data import cci
from apps.analysis.data.base import DatasetUnavailable
from apps.analysis.ops import water

RAINFED, IRRIGATED, MOSAIC = 1, 2, 3
CODES = {10: RAINFED, 11: RAINFED, 12: RAINFED, 20: IRRIGATED, 30: MOSAIC}
CLASSES = {RAINFED: ("Rainfed cropland", "#E8B93C"), IRRIGATED: ("Irrigated or flooded cropland", "#2B7BBA"), MOSAIC: ("Mostly cropland, mixed with natural land", "#C9A27A")}
CHANGES = {1: ("Cropland in both years", "#D9C67A"), 2: ("New cropland", "#1A9850"), 3: ("No longer cropland", "#B2182B"), 4: ("Newly irrigated", "#2B7BBA"), 5: ("No longer irrigated", "#F4A582")}
LOOKUP = np.zeros(256, "uint8")
for code, kind in CODES.items():
    LOOKUP[code] = kind


def km(v):
    v = round(v, 2) if v < 10 else round(v, 1) if v < 1000 else round(v)
    return int(v) if v == int(v) else v


def changes(a, b):
    """What happened to each pixel between two years (0: never cropland)."""
    out = np.zeros(a.shape, "uint8")
    out[(a > 0) & (b > 0)] = 1
    out[(a == 0) & (b > 0)] = 2
    out[(a > 0) & (b == 0)] = 3
    out[(a > 0) & (a != IRRIGATED) & (b == IRRIGATED)] = 4
    out[(a == IRRIGATED) & (b > 0) & (b != IRRIGATED)] = 5
    return out


def run(ctx):
    y0, y1 = sorted((int(ctx.period("start")), int(ctx.period("end"))))
    bbox = ctx.bbox()
    grid = cci.grid(bbox)
    where = water.places(ctx, int(ctx.params.get("zone_level") or 2))
    weights = [water.weigh(g, grid) for _, g in where]
    try:
        files = cci.files(bbox)
        years = [y for y in range(y0, y1 + 1) if files.get(y)]
        if not years:
            raise AnalysisError("There is no land cover map of the area for these years.")
        ctx.progress(10)
        with ThreadPoolExecutor(max_workers=6) as pool:
            maps = dict(zip(years, pool.map(lambda y: cci.read(y, bbox, files[y]), years)))
    except DatasetUnavailable as exc:
        raise AnalysisError(str(exc)) from None
    if not any((m[weights[0][0], weights[0][1]] > 0).any() for m in maps.values()):
        raise AnalysisError("The land cover maps have no data inside the area.")
    ctx.record_dataset("cci_lc", {"id": "esa_cci_lc", "title": "ESA CCI / C3S land cover, yearly", "kind": "raster", "resolution": "300 m",
                                  "reference_date": f"{years[0]} to {years[-1]}" if len(years) > 1 else str(years[0]), "citation": cci.CITATION, "licence": "Free with attribution"})
    ctx.progress(65)
    kinds = {y: LOOKUP[m] for y, m in maps.items()}
    areas = {y: [[float(w[2][k[w[0], w[1]] == c].sum()) for c in CLASSES] for w in weights] for y, k in kinds.items()}
    full = [float(w[2].sum()) for w in weights]
    first, last = years[0], years[-1]
    many = last > first

    rain, irrigated, mixed = areas[last][0]
    crop = rain + irrigated + mixed
    before = sum(areas[first][0])
    ctx.add_metric("cropland", f"Cropland, {last}", km(crop), "km²", note=f"{100 * crop / full[0]:.0f}% of the area")
    ctx.add_metric("share", "Cropland share", round(100 * crop / full[0], 1), "% of area", note=str(last))
    ctx.add_metric("irrigated", f"Irrigated cropland, {last}", km(irrigated), "km²", note=f"{100 * irrigated / crop:.0f}% of the cropland" if crop else "")
    if many:
        ctx.add_metric("change", f"Change since {first}", f"{'' if not km(abs(crop - before)) else '+' if crop > before else '−'}{km(abs(crop - before))}", "km²", note="of cropland")
        ctx.add_chart("series", "Cropland per year", [
            {"name": "All cropland", "points": [[str(y), km(sum(areas[y][0]))] for y in years]},
            {"name": "Irrigated", "points": [[str(y), km(areas[y][0][1])] for y in years]}], x_label="Year", y_label="Area", unit="km²")
    ctx.add_table("values", "Cropland per year", [{"key": "year", "label": "Year"}, {"key": "rainfed", "label": "Rainfed", "unit": "km²"}, {"key": "irrigated", "label": "Irrigated", "unit": "km²"},
                  {"key": "mixed", "label": "Mixed, mostly cropland", "unit": "km²"}, {"key": "total", "label": "All cropland", "unit": "km²"}, {"key": "share", "label": "Share", "unit": "%"}],
                  [{"year": y, "rainfed": km(a[0]), "irrigated": km(a[1]), "mixed": km(a[2]), "total": km(sum(a)), "share": round(100 * sum(a) / full[0], 1)} for y in years for a in [areas[y][0]]])
    rows = []
    for z, (name, _) in list(enumerate(where))[1:]:
        a, b = sum(areas[first][z]), sum(areas[last][z])
        rows.append({"unit": name, "total": km(b), "irrigated": km(areas[last][z][1]), "share": round(100 * b / full[z], 1) if full[z] else None, **({"change": round(b - a, 1) or 0} if many else {})})
    rows.sort(key=lambda x: -x["total"])
    ctx.add_table("per_zone", f"Cropland per administrative unit, {last}", [{"key": "unit", "label": "Unit"}, {"key": "total", "label": "Cropland", "unit": "km²"}, {"key": "irrigated", "label": "Irrigated", "unit": "km²"},
                  {"key": "share", "label": "Share of the unit", "unit": "%"}] + ([{"key": "change", "label": f"Change since {first}", "unit": "km²"}] if many else []), rows)
    ctx.progress(80)

    def draw(name, title, arr, classes):
        inside = set(np.unique(arr[weights[0][0], weights[0][1]]).tolist())
        items = [{"value": v, "color": c, "label": lab} for v, (lab, c) in classes.items() if v in inside] or [{"value": v, "color": c, "label": lab} for v, (lab, c) in classes.items()]
        ctx.add_raster(name, title, water.map_raster(ctx, np.where(arr > 0, arr, np.nan), grid), legend={"type": "classes", "items": items})

    draw("cropland_map", f"Cropland, {last}", kinds[last], CLASSES)
    if many:
        draw("change_map", f"Change of cropland, {first} to {last}", changes(kinds[first], kinds[last]), CHANGES)
    water.write_csv(ctx, "cropland.csv", "Cropland per year and administrative unit (CSV)", ["place", "year", "rainfed_km2", "irrigated_km2", "mostly_cropland_km2"],
                    [[name, y, *(round(v, 3) for v in areas[y][z])] for z, (name, _) in enumerate(where) for y in years])
    text = f"In {last}, crops covered {km(crop):,} km², {100 * crop / full[0]:.0f}% of the area; "
    text += f"{km(irrigated):,} km² of it was irrigated or flooded." if irrigated else "the map shows no irrigated cropland."
    if many:
        text += f" Since {first}, cropland has " + ("stayed about the same." if abs(crop - before) < 0.01 * max(before, 1) else f"{'grown' if crop > before else 'shrunk'} by {km(abs(crop - before)):,} km².")
    ctx.summary(text + " Pixels are 300 m, so small fields and small irrigation schemes can be missing, and the data ends in 2020.")
