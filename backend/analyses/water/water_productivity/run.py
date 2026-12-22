"""Biomass per m³ of water (FAO WaPOR v3 level 1), the gap to the best land in the area, and what closing it could bring."""
import numpy as np

from apps.analysis.core.errors import AnalysisError
from apps.analysis.ops import water

WATER = {"GBWP": "AETI", "NBWP": "T"}
WP = ["#A50026", "#F46D43", "#FEE08B", "#D9EF8B", "#66BD63", "#1A9850", "#006837"]
GAP = ["#F7F7F7", "#FDDBC7", "#F4A582", "#D6604D", "#B2182B", "#67001F"]


def percentile(v, weight, q):
    """The value that q % of the weight lies below."""
    o = np.argsort(v)
    cum = np.cumsum(weight[o])
    return float(v[o][min(len(o) - 1, int(np.searchsorted(cum, q / 100 * cum[-1])))])


def run(ctx):
    product = ctx.params.get("product") or "GBWP"
    crop = (ctx.params.get("land") or "crop") == "crop"
    q = float(ctx.params.get("target") or 95)
    start, end = sorted((ctx.period("start"), ctx.period("end")))
    wet = WATER[product]
    wp_steps, water_steps = ({s.label: s for s in water.make_steps(p, "A", start, end)} for p in (product, wet))
    years = [y for y in wp_steps if y in water_steps]
    if not years:
        raise AnalysisError("FAO publishes no water productivity for these years.")
    wanted = {product: [wp_steps[y] for y in years], wet: [water_steps[y] for y in years]}
    water.record(ctx, wet, wanted[wet])
    water.record(ctx, product, wanted[product])
    span = years[0] if len(years) == 1 else f"{years[0]} to {years[-1]}"
    land = "cropland" if crop else "land"

    where = water.places(ctx, int(ctx.params.get("zone_level") or 2))
    weights, per_year = None, []
    for i, arrays, grids in water.read_steps(ctx, wanted):
        wp, mm = arrays[product], arrays[wet]
        if wp is None or mm is None:
            per_year.append((years[i], None, None))
            continue
        if weights is None:
            grid = grids[product]
            keep = water.cropland(ctx, grid) if crop else None
            weights = [water.weigh(g, grid, keep) for _, g in where]
            if not weights[0][2].sum() > 0:
                raise AnalysisError("WorldCover maps no cropland in the area at 300 m. Choose “All land”.")
            bio, use, n = np.zeros(grid.shape), np.zeros(grid.shape), np.zeros(grid.shape, "int32")
        mm = water.onto(mm, grids[wet], grid)
        ok = np.isfinite(wp) & np.isfinite(mm) & (mm > 1)
        kg = np.where(ok, wp * mm * 10, np.nan)            # kg/ha: 1 mm = 10 m³/ha
        m3 = np.where(ok, mm * 10, np.nan)
        b, u = water.mean_of(kg, weights[0]), water.mean_of(m3, weights[0])
        per_year.append((years[i], b, u))
        bio[ok] += kg[ok]
        use[ok] += m3[ok]
        n[ok] += 1
    if weights is None or not any(b for _, b, _ in per_year):
        raise AnalysisError("WaPOR has no water productivity values inside the area for these years.")

    with np.errstate(invalid="ignore", divide="ignore"):
        wp = np.where(use > 0, bio / use, np.nan)
        use_y = np.where(n > 0, use / np.maximum(n, 1), np.nan)       # m³/ha per year
        bio_y = np.where(n > 0, bio / np.maximum(n, 1), np.nan)

    def pixels(w):
        r, c, km2 = w
        ok = np.isfinite(wp[r, c])
        return wp[r, c][ok], bio_y[r, c][ok], use_y[r, c][ok], km2[ok] * 100      # …, ha

    v, b, u, ha = pixels(weights[0])
    mean = float((b * ha).sum() / (u * ha).sum())
    target = percentile(v, ha, q)

    def potential(v, b, u, ha):
        """(extra biomass in t, water saved in million m³) per year if land below the target reached it."""
        low = v < target
        return float(((target - v[low]) * u[low] * ha[low]).sum()) / 1000, float(((u[low] - b[low] / target) * ha[low]).sum()) / 1e6

    gain, saved = potential(v, b, u, ha)
    gap = 100 * (target - mean) / target
    more = 100 * gain / (float((b * ha).sum()) / 1000)
    ctx.add_metric("productivity", "Water productivity", round(mean, 2), "kg/m³", note=f"{land}, {span}")
    ctx.add_metric("target", "Target", round(target, 2), "kg/m³", note=f"reached by the best {100 - q:g}% of the {land}")
    ctx.add_metric("gap", "Gap to the target", round(gap), "%")
    ctx.add_metric("biomass_gain", "Extra biomass with the same water", round(gain) if gain >= 100 else round(gain, 1), "t per year", note=f"{more:.0f}% more than now")
    ctx.add_metric("water_saving", "Or water saved for the same biomass", round(saved, 1) if saved >= 1 else round(saved, 3), "million m³ per year")
    if len(years) > 1:
        ctx.add_chart("series", "Water productivity per year", [{"name": land.capitalize(), "points": [[y, round(x / m, 2) if x and m else None] for y, x, m in per_year]}],
                      x_label="Year", y_label="Water productivity", unit="kg/m³", kind="bar")
    ctx.add_table("values", "Biomass and water per year", [
        {"key": "year", "label": "Year"}, {"key": "wp", "label": "Water productivity", "unit": "kg/m³"}, {"key": "bio", "label": "Biomass", "unit": "kg/ha"},
        {"key": "water", "label": "Water used", "unit": "m³/ha"}],
        [{"year": y, "wp": round(x / m, 2) if x and m else None, "bio": round(x) if x is not None else None, "water": round(m) if m is not None else None} for y, x, m in per_year])
    rows = []
    for (name, _), w in list(zip(where, weights))[1:]:
        zv, zb, zu, zh = pixels(w)
        if not zv.size:
            rows.append({"unit": name, "wp": None, "gap": None, "gain": None, "saved": None, "km2": 0})
            continue
        m = float((zb * zh).sum() / (zu * zh).sum())
        g, s = potential(zv, zb, zu, zh)
        rows.append({"unit": name, "wp": round(m, 2), "gap": max(0, round(100 * (target - m) / target)), "gain": round(g), "saved": round(s, 2), "km2": round(float(zh.sum()) / 100, 1)})
    rows.sort(key=lambda x: 999 if x["wp"] is None else x["wp"])
    ctx.add_table("per_zone", "Water productivity per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "wp", "label": "Water productivity", "unit": "kg/m³"}, {"key": "gap", "label": "Gap", "unit": "%"},
        {"key": "gain", "label": "Extra biomass", "unit": "t per year"}, {"key": "saved", "label": "Or water saved", "unit": "million m³ per year"},
        {"key": "km2", "label": land.capitalize(), "unit": "km²"}], rows)
    if crop:
        wp = np.where(keep, wp, np.nan)
    from apps.analysis.render import legend as L
    m = water.map_raster(ctx, wp, grid)
    ctx.add_raster("productivity_map", f"Water productivity, {span}", m, unit="kg/m³", legend=L.ramp(m.data, WP, "kg/m³"))
    g = m.like(np.where(np.isfinite(m.data), np.maximum(0, 100 * (target - m.data) / target), np.nan))
    ctx.add_raster("gap_map", f"Gap to the target of {target:.2f} kg/m³", g, unit="%", legend={"type": "ramp", "palette": GAP, "min": 0, "max": 60, "unit": "%", "open_max": True})
    water.write_csv(ctx, "water_productivity.csv", "Per administrative unit (CSV)", ["place", "kg_per_m3", "gap_percent", "extra_biomass_t", "water_saved_million_m3", "area_km2"],
                    [[x["unit"], x["wp"], x["gap"], x["gain"], x["saved"], x["km2"]] for x in rows])
    ctx.summary(f"The {land} produced {mean:.2f} kg of biomass per m³ of {'water' if product == 'GBWP' else 'water used by plants'} ({span}), {gap:.0f}% below the {target:.2f} kg/m³ reached by the best {100 - q:g}%. "
                f"Closing the whole gap would give about {gain:,.0f} t more biomass a year with the same water, or save {saved:,.{1 if saved >= 1 else 3}f} million m³ for the same biomass. "
                "This is an upper limit: soils, crops and rainfall differ within the area, and biomass is all plant matter, not yield.")
