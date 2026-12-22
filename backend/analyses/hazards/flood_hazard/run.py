"""River flood depth and frequency (JRC, 90 m), and the people, land, roads and services in the flooded land."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely

from apps.analysis.core.errors import AnalysisError
from apps.analysis.data import flood
from apps.analysis.data.base import DatasetUnavailable
from apps.analysis.ops import grid as G
from apps.analysis.ops import inventory, vector
from apps.analysis.ops import landcover as LC
from apps.analysis.ops import people as P

DEPTHS = [0.5, 1, 2, 5]
DEPTH_ITEMS = [("Under 0.5 m", "#C6DBEF"), ("0.5–1 m", "#9ECAE1"), ("1–2 m", "#4292C6"), ("2–5 m", "#08519C"), ("Over 5 m", "#54278F")]
OFTEN = ["#67000D", "#CB181D", "#EF3B2C", "#FB6A4A", "#FC9272", "#FCBBA1", "#FEE0D2"]
CROPLAND, BUILT, OPEN_WATER = 40, 50, 80
ROAD_STEP_M = 50


def _read_all(ctx):
    """{return period: depth} and the permanent water, on JRC's own grid."""
    whats, bbox = [*flood.PERIODS, flood.WATER], ctx.bbox(buffer_m=300)
    try:
        with ThreadPoolExecutor(4) as pool:
            got = dict(zip(whats, pool.map(lambda w: flood.read(w, bbox), whats)))
    except (DatasetUnavailable, OSError, ValueError) as exc:
        raise AnalysisError(str(exc) if isinstance(exc, DatasetUnavailable) else "JRC's flood maps couldn't be read. Try again later.") from None
    ctx.record_dataset("flood", flood.SOURCE)
    return got


def road_km(ctx, layer, grid, inside, wet):
    """(km of road inside the area, km of it on `wet` cells), from points every 50 m along the roads."""
    m = np.maximum(np.ceil(shapely.length(layer.geoms) / ROAD_STEP_M).astype(int), 1)
    which = np.repeat(np.arange(len(m)), m)
    k = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m)
    pts = shapely.line_interpolate_point(shapely.line_merge(layer.geoms)[which], (k + 0.5) / m[which], normalized=True)
    each = (shapely.length(layer.geoms) / m)[which] / 1000
    ins, hit = at(ctx, pts, grid, inside), at(ctx, pts, grid, wet)
    return float(each[ins].sum()), float(each[hit & ins].sum())


def at(ctx, points, grid, mask):
    """The mask's value under each point (metric frame); False outside the grid."""
    xy = shapely.get_coordinates(P.to_grid_coords(ctx.frame.to_deg(points), grid.crs))
    c, r = ~grid.transform * (xy[:, 0], xy[:, 1])
    r, c = np.floor(r).astype(int), np.floor(c).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < grid.shape[0]) & (c < grid.shape[1])
    out = np.zeros(len(r), bool)
    out[ok] = mask[r[ok], c[ok]]
    return out


def run(ctx):
    rp, year, level = int(ctx.params.get("return_period") or 100), int(ctx.period("year")), int(ctx.params.get("zone_level") or 2)
    pop, src = P.read_population(ctx, year, P.population_source(ctx, [year]))      # sets the 100 m grid
    grid, inside = pop.grid, ctx.area_mask(pop)
    people, px = np.nan_to_num(pop.data, nan=0.0), grid.pixel_area_m2 / 1e6
    ctx.progress(20)
    maps = _read_all(ctx)
    put = lambda what: G.reproject(G.Raster(*maps.pop(what), "EPSG:4326"), grid, "nearest").data  # noqa: E731
    codes = LC.codes_of(ctx.raster("landcover"), LC.WORLDCOVER)
    # JRC's water is a little smaller than the lakes: WorldCover's is added, or their shores would count as flooded.
    water = inside & ((np.nan_to_num(put(flood.WATER), nan=0) == 1) | (codes == OPEN_WATER))
    land = inside & ~water                                                          # rivers and lakes are always wet: not flooding
    if not land.any():
        raise AnalysisError("The whole area is permanent water, so there is no land that could flood.")
    often = np.zeros(grid.shape, "uint8")                                           # 1: from the 10-year flood ... 7: only in the 500-year flood
    depth = None
    for i, p in reversed(list(enumerate(flood.PERIODS, 1))):
        d = put(p)
        often[land & (d > 0)] = i
        if p == rp:
            depth = np.where(land & (d > 0), d, np.nan).astype("float32")
    wet = np.isfinite(depth)
    ctx.progress(50)

    land_km2, total = float(land.sum()) * px, P.people(people, land)
    km2 = lambda m: float(m.sum()) * px  # noqa: E731
    pct = lambda a, b: round(100 * a / b, 1) if b else 0.0  # noqa: E731
    wet_km2, wet_people = km2(wet), P.people(people, wet)
    ctx.progress(65)

    # What lies in the flooded land ------------------------------------------------------------------------------
    exposed = [{"what": src["people"].capitalize(), "unit": "", "total": round(total), "flooded": round(wet_people), "share": pct(wet_people, total)}]
    for name, code in (("Cropland", CROPLAND), ("Built-up land", BUILT)):
        m = land & (codes == code)
        exposed.append({"what": name, "unit": "km²", "total": round(km2(m), 1), "flooded": round(km2(m & wet), 1), "share": pct(km2(m & wet), km2(m))})
    missing = []
    roads = ctx.try_features("roads")
    if roads is None:
        missing.append("roads")
    elif len(roads):
        a, b = road_km(ctx, roads, grid, inside, wet)
        exposed.append({"what": "Roads", "unit": "km", "total": round(a, 1), "flooded": round(b, 1), "share": pct(b, a)})
    for name, label in (("schools", "Schools"), ("health", "Health facilities")):
        layer = ctx.try_features(name)
        if layer is None:
            missing.append(label.lower())
            continue
        if not len(layer):
            continue
        layer = layer.subset(inventory.once(layer, [label] * len(layer)))
        pts = vector.anchor(layer.geoms)
        ins = at(ctx, pts, grid, inside)
        hit = at(ctx, pts, grid, wet) & ins
        exposed.append({"what": label, "unit": "", "total": int(ins.sum()), "flooded": int(hit.sum()), "share": pct(int(hit.sum()), int(ins.sum()))})
    if missing:
        ctx.log(f"OpenStreetMap couldn't be read for: {', '.join(missing)}")
    ctx.progress(80)

    # Results ----------------------------------------------------------------------------------------------------
    flood_name = f"{rp}-year flood"
    ctx.add_metric("flooded_km2", f"Land flooded in a {flood_name}", round(wet_km2, 1), "km²", note=f"{pct(wet_km2, land_km2):g}% of the land")
    ctx.add_metric("flooded_people", f"{src['people'].capitalize()} living there", round(wet_people), src["people"], note=f"{pct(wet_people, total):g}% of {total:,.0f}; {src['name']} {src['year']}")
    ctx.add_metric("mean_depth", "Mean depth where it floods", round(float(depth[wet].mean()), 1) if wet.any() else None, "m")
    frequent = land & (often == 1)
    ctx.add_metric("frequent_km2", "Land flooded in a 10-year flood", round(km2(frequent), 1), "km²", note=f"{P.people(people, frequent):,.0f} {src['people']}")
    ctx.add_table("exposed", f"What a {flood_name} reaches", [
        {"key": "what", "label": "What"}, {"key": "total", "label": "In the area"}, {"key": "flooded", "label": "In flooded land"},
        {"key": "unit", "label": "Unit"}, {"key": "share", "label": "Share", "unit": "%"}], exposed,
        note="Roads, schools and health facilities as mapped in OpenStreetMap; cropland and built-up land from ESA WorldCover.")
    bands = np.digitize(depth, DEPTHS)
    ctx.add_table("depths", f"Depth of a {flood_name}", [
        {"key": "depth", "label": "Depth"}, {"key": "km2", "label": "Area", "unit": "km²"}, {"key": "people", "label": "People"}],
        [{"depth": name, "km2": round(km2(wet & (bands == i)), 1), "people": round(P.people(people, wet & (bands == i)))} for i, (name, _) in enumerate(DEPTH_ITEMS)])
    periods = []
    for i, p in enumerate(flood.PERIODS, 1):
        m = (often > 0) & (often <= i)
        periods.append({"period": f"{p} years", "chance": round(100 / p, 1), "km2": round(km2(m), 1), "share": pct(km2(m), land_km2), "people": round(P.people(people, m))})
    ctx.add_table("periods", "Floods from frequent to rare", [
        {"key": "period", "label": "Return period"}, {"key": "chance", "label": "Chance in any year", "unit": "%"}, {"key": "km2", "label": "Flooded land", "unit": "km²"},
        {"key": "share", "label": "Of the land", "unit": "%"}, {"key": "people", "label": "People"}], periods)
    ctx.add_chart("people_by_period", "People in flooded land, by return period", [{"name": "People", "points": [[r["period"], r["people"]] for r in periods]}],
                  x_label="Return period", y_label="People", kind="bar", x_every=1)
    rows = []
    for _, _, name, m in ctx.zone_masks(pop, level):
        z = m & land
        if z.any():
            f = z & wet
            rows.append({"unit": name, "km2": round(km2(f), 1), "share": pct(km2(f), km2(z)), "people": round(P.people(people, f)), "people_share": pct(P.people(people, f), P.people(people, z))})
    rows.sort(key=lambda r: -r["people"])
    ctx.add_table("per_zone", f"{flood_name[0].upper() + flood_name[1:]} per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "km2", "label": "Flooded land", "unit": "km²"}, {"key": "share", "label": "Of the land", "unit": "%"},
        {"key": "people", "label": "People"}, {"key": "people_share", "label": "Of the people", "unit": "%"}], rows)
    limits = "The maps cover rivers only, not flash floods, coastal floods or small streams, and leave out dykes and other protection."
    if often.any():
        if wet.any():
            ctx.add_raster("depth", f"Water depth, {flood_name}", pop.like(depth), unit="m",
                           legend={"type": "ranges", "breaks": DEPTHS, "unit": "m", "items": [{"color": c, "label": n} for n, c in DEPTH_ITEMS]})
        ctx.add_raster("frequency", "How often land floods", pop.like(np.where(often > 0, often, np.nan)), legend={"type": "classes", "items": [
            {"value": i, "color": OFTEN[i - 1], "label": f"From the {p}-year flood"} for i, p in enumerate(flood.PERIODS, 1)]})
        units = f" The most people are in {rows[0]['unit']} ({rows[0]['people']:,})." if len(rows) > 1 and rows[0]["people"] else ""
        ctx.summary(f"A {flood_name} (a {100 / rp:g}% chance in any year) would cover {wet_km2:,.1f} km², {pct(wet_km2, land_km2):g}% of the land, where {wet_people:,.0f} "
                    f"{src['people']} live ({pct(wet_people, total):g}%).{units} {limits}")
    else:
        ctx.summary(f"No river flooding is mapped in the area, even in a 500-year flood. {limits}")
    ctx.progress(100)
