"""Open water over the years (JRC Global Surface Water, Landsat 30 m): permanent and seasonal area, how often, gains and losses."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from apps.analysis.core.errors import AnalysisError
from apps.analysis.data import surface_water as J
from apps.analysis.ops import water

SEEN_MIN = 0.8           # a year counts when this share of the places that were ever water was seen
KNOWN = (2000, 2013)     # well-seen years that show which places JRC followed from the start
END_YEARS = 3            # years at each end that decide the change
AT_ONCE = 4
OFTEN = ["#FFF1C9", "#A8DDB5", "#4EB3D3", "#2B8CBE", "#084081"]
WATER = {J.SEASONAL: ("Seasonal water", "#7FCDEE"), J.PERMANENT: ("Permanent water", "#0B4F9E")}
# (class at the start, class at the end) -> (value, label, colour)
CHANGES = {
    (3, 3): (1, "Permanent, unchanged", "#0B4F9E"), (2, 2): (2, "Seasonal, unchanged", "#7FCDEE"),
    (1, 3): (3, "New permanent water", "#1A9850"), (1, 2): (4, "New seasonal water", "#A6D96A"),
    (3, 1): (5, "Lost permanent water", "#B2182B"), (2, 1): (6, "Lost seasonal water", "#F4A582"),
    (2, 3): (7, "Seasonal to permanent", "#35978F"), (3, 2): (8, "Permanent to seasonal", "#BF812D"),
}


def middle(maps):
    """The middle class of a few yearly maps, ignoring years a pixel wasn't seen (0 where it never was)."""
    a = np.sort(np.stack(maps), axis=0)                 # unseen (0) first
    first = (a == 0).sum(axis=0)
    k = np.minimum(first + (len(maps) - first) // 2, len(maps) - 1)
    return np.take_along_axis(a, k[None], axis=0)[0]


def r_km2(v):
    return round(v, 3) if v < 1 else round(v, 2) if v < 100 else round(v)


def run(ctx):
    y0, y1 = sorted((int(ctx.period("start")), int(ctx.period("end"))))
    years = list(range(y0, y1 + 1))
    bbox = ctx.bbox(60)
    grid = J.grid(bbox)
    where = water.places(ctx, int(ctx.params.get("zone_level") or 2))
    ever = J.read("occurrence", bbox) > 0
    # JRC added places to its yearly maps when they first held water (from 2015 on). Before that they are blank, which
    # means land there, not "unseen".
    followed = np.logical_or(*(J.read(y, bbox) > 0 for y in KNOWN))
    weights = []
    for _, g in where:                    # only pixels that were ever water matter: keeps large areas light
        weights.append(water.weigh(g, grid, ever))
    full = [float(water.weigh(g, grid)[2].sum()) for _, g in where]
    ctx.progress(10)
    r, c, km2 = weights[0]
    from_start = followed[r, c]
    total = float(km2[from_start].sum())

    rows, areas, maps, seen_n, wet_n, short = [], {}, {}, np.zeros(grid.shape, "uint8"), np.zeros(grid.shape, "uint8"), []
    with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
        for k in range(0, len(years), AT_ONCE):
            for y, m in zip(years[k:k + AT_ONCE], pool.map(lambda v: J.read(v, bbox), years[k:k + AT_ONCE])):
                seen = float(km2[(m[r, c] > 0) & from_start].sum()) / total if total else 1.0
                if seen < SEEN_MIN:
                    short.append(y)
                    rows.append({"year": y, "permanent": None, "seasonal": None, "total": None, "seen": round(100 * seen)})
                    continue
                m = np.where(ever, np.where((m == J.UNKNOWN) & ~followed, J.LAND, m), 0).astype("uint8")
                v = m[r, c]
                p, s = float(km2[v == J.PERMANENT].sum()), float(km2[v == J.SEASONAL].sum())
                rows.append({"year": y, "permanent": r_km2(p), "seasonal": r_km2(s), "total": r_km2(p + s), "seen": round(100 * seen)})
                areas[y] = [(float(w[2][m[w[0], w[1]] == J.PERMANENT].sum()), float(w[2][m[w[0], w[1]] == J.SEASONAL].sum())) for w in weights]
                seen_n += m > 0
                wet_n += m >= J.SEASONAL
                maps[y] = m
                for done in list(maps):    # keep only the years at each end
                    if done not in sorted(areas)[:END_YEARS] and done not in sorted(areas)[-END_YEARS:]:
                        del maps[done]
            ctx.progress(10 + 65 * min(len(years), k + AT_ONCE) / len(years))
    ctx.record_dataset("jrc_water", {"id": "jrc_gsw_yearly", "title": "JRC Global Surface Water v1.4, yearly", "citation": "Pekel et al. (2016), EC JRC / Google",
                                     "resolution": "30 m", "reference_date": f"{y0} to {y1}" if y1 > y0 else str(y0), "licence": "Free with attribution"})
    ok = sorted(areas)
    if not ok:
        raise AnalysisError("Landsat saw too little of the area's water in these years (clouds, or few images before 2000). Choose more or later years.")
    if short:
        ctx.log(f"Too little seen, left out: {', '.join(map(str, short))}")
    first, last = ok[0], ok[-1]
    p1, s1 = areas[last][0]
    wet = float(km2[wet_n[r, c] > 0].sum())
    ctx.add_metric("permanent", f"Permanent water, {last}", r_km2(p1), "km²", note="there all year")
    ctx.add_metric("seasonal", f"Seasonal water, {last}", r_km2(s1), "km²", note="there part of the year")
    ctx.add_metric("ever", "Water at some time", r_km2(wet), "km²", note=f"in at least one year, {first} to {last}" if len(ok) > 1 else str(last))

    change = None
    if len(ok) > 1:
        n = min(END_YEARS, len(ok) // 2)
        a, b = middle([maps[y] for y in ok[:n]]), middle([maps[y] for y in ok[-n:]])
        change = np.zeros(grid.shape, "uint8")
        for (i, j), (value, _, _) in CHANGES.items():
            change[(a == i) & (b == j)] = value
        early = f"{ok[0]}–{ok[n - 1]}" if n > 1 else str(ok[0])
        late = f"{ok[-n]}–{ok[-1]}" if n > 1 else str(ok[-1])
        cv = change[r, c]
        by = {value: float(km2[cv == value].sum()) for value, _, _ in CHANGES.values()}
        gained, lost = by[3] + by[4], by[5] + by[6]
        ctx.add_metric("gained", "New water", r_km2(gained), "km²", note=f"{late} against {early}")
        ctx.add_metric("lost", "Lost water", r_km2(lost), "km²", note=f"{late} against {early}")
        at = {row["year"]: row for row in rows}
        ctx.add_chart("series", "Area of water per year", [
            {"name": name, "points": [[str(y), at[y][key]] for y in years]} for name, key in (("Permanent water", "permanent"), ("Seasonal water", "seasonal"))],
            x_label="Year", y_label="Area", unit="km²", note="Gaps are years in which Landsat saw too little of the water." if short else "")
    ctx.add_table("values", "Area of water per year", [
        {"key": "year", "label": "Year"}, {"key": "permanent", "label": "Permanent", "unit": "km²"}, {"key": "seasonal", "label": "Seasonal", "unit": "km²"},
        {"key": "total", "label": "Total", "unit": "km²"}, {"key": "seen", "label": "Seen by Landsat", "unit": "%"}], rows,
        note=f"Years with less than {SEEN_MIN:.0%} seen have no figures." if short else "")
    if change is not None:
        ctx.add_table("changes", f"What changed, {early} to {late}", [{"key": "label", "label": "Change"}, {"key": "km2", "label": "Area", "unit": "km²"}],
                      [{"label": label, "km2": r_km2(by[value])} for value, label, _ in CHANGES.values()])
    zone_rows = []
    for z, (name, _) in list(enumerate(where))[1:]:
        (pa, sa), (pb, sb) = areas[first][z], areas[last][z]
        row = {"unit": name, "permanent": r_km2(pb), "seasonal": r_km2(sb), "share": round(100 * (pb + sb) / full[z], 2) if full[z] else None}
        if last > first:
            row["change"] = round(pb + sb - pa - sa, 2)
        zone_rows.append(row)
    zone_rows.sort(key=lambda x: -(x["permanent"] + x["seasonal"]))
    ctx.add_table("per_zone", f"Water per administrative unit, {last}", [
        {"key": "unit", "label": "Unit"}, {"key": "permanent", "label": "Permanent", "unit": "km²"}, {"key": "seasonal", "label": "Seasonal", "unit": "km²"},
        {"key": "share", "label": "Share of the unit", "unit": "%"}] + ([{"key": "change", "label": f"Change since {first}", "unit": "km²"}] if last > first else []), zone_rows)
    ctx.progress(82)

    def draw(name):
        if name == "often" and len(ok) > 1:
            with np.errstate(invalid="ignore", divide="ignore"):
                often = np.where(wet_n > 0, 100.0 * wet_n.astype("float32") / np.maximum(seen_n, 1), np.nan)
            ctx.add_raster("often", f"How often there was water, {first} to {last}", water.map_raster(ctx, often, grid), unit="%",
                           legend={"type": "ramp", "palette": OFTEN, "min": 0, "max": 100, "unit": "% of years"})
        elif name == "change" and change is not None:
            ctx.add_raster("change", f"What changed, {early} to {late}", water.map_raster(ctx, np.where(change > 0, change, np.nan), grid),
                           legend={"type": "classes", "items": [{"value": v, "color": col, "label": lab} for v, lab, col in CHANGES.values()]})
        elif name == "year":
            m = maps[last]
            ctx.add_raster("year", f"Water in {last}", water.map_raster(ctx, np.where(m >= J.SEASONAL, m, np.nan), grid),
                           legend={"type": "classes", "items": [{"value": v, "color": col, "label": lab} for v, (lab, col) in WATER.items()]})

    chosen = ctx.params.get("show") or "often"
    for name in [chosen] + [k for k in ("often", "change", "year") if k != chosen]:    # the first is on when the result opens
        draw(name)
    water.write_csv(ctx, "surface_water.csv", "Water per year and administrative unit (CSV)", ["place", "year", "permanent_km2", "seasonal_km2"],
                    [[name, y, round(areas[y][z][0], 4), round(areas[y][z][1], 4)] for z, (name, _) in enumerate(where) for y in ok])

    if wet == 0:
        ctx.summary(f"Landsat saw no open water in the area between {first} and {last}. Streams and ponds narrower than about 30 m don't show.")
        return
    text = f"In {last} the area had {r_km2(p1):g} km² of permanent and {r_km2(s1):g} km² of seasonal open water."
    if change is not None:
        text += f" Between {early} and {late}, {r_km2(gained):g} km² of water appeared and {r_km2(lost):g} km² disappeared."
    ctx.summary(text + " Streams and ponds narrower than about 30 m don't show, and the data ends in 2021.")
