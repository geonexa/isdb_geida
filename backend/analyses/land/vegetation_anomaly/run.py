"""Vegetation of a year against the normal of earlier years (MODIS, 250 m, every 16 days)."""
import numpy as np

from apps.analysis.ops import seasons, water

GREENS = ["#A50026", "#F46D43", "#FEE08B", "#A6D96A", "#1A9850", "#00441B"]
DIFF = ["#8C510A", "#D8B365", "#F5F5F5", "#7FBC41", "#276419"]
CONDITION = [("Very poor (under 20)", "#A50026"), ("Poor (20–40)", "#F46D43"), ("Normal (40–60)", "#FEE08B"), ("Good (60–80)", "#A6D96A"), ("Very good (80 and above)", "#1A9850")]
BREAKS = [20, 40, 60, 80]
NEAR = 0.02             # differences under this say little (the satellite's drift alone can give 0.01)


def r3(v):
    return None if v is None or not np.isfinite(v) else round(float(v), 3)


def run(ctx):
    index = ctx.params.get("index") or "ndvi"
    name, year = index.upper(), int(ctx.period("year"))
    base = sorted((int(ctx.period("base_start")), int(ctx.period("base_end"))))
    c = seasons.compare(ctx, index, year, base, seasons.SEASONS[ctx.params.get("season") or "year"])
    normal_years = f"{c.base[0]} to {c.base[-1]}"
    ctx.record_dataset("modis_vegetation", {"id": "modis_mod13q1", "title": "MODIS Terra vegetation indices (MOD13Q1 v061)", "kind": "raster", "resolution": "250 m",
                                            "reference_date": f"{normal_years}, {year}", "citation": "NASA LP DAAC, MOD13Q1 v061 (Didan 2021)", "licence": "Free and open (NASA)"})
    area = c.places[0]
    percent = 100 * area.anomaly / area.normal if area.normal > 0.05 else None
    r, col, km2 = seasons.weigh(ctx.area_geojson, c.grid)
    cond = c.condition_map[r, col]
    ok = np.isfinite(cond)
    share = [100 * float(km2[ok & (np.digitize(np.where(ok, cond, 0), BREAKS) == k)].sum()) / max(float(km2[ok].sum()), 1e-9) for k in range(5)]
    rank, of = c.rank

    ctx.add_metric("mean", f"Mean {name}", r3(area.value), "", note=f"{c.span}; normal is {r3(area.normal):g}")
    ctx.add_metric("anomaly", "Difference from normal", f"{area.anomaly:+.3f}" if percent is None else f"{percent:+.1f}", "" if percent is None else "%", note=f"normal: {normal_years}")
    ctx.add_metric("poor_share", "Vegetation in poor condition", round(share[0] + share[1]), "% of area", note="near the worst of the normal years")
    ctx.add_metric("rank", "Rank", f"{seasons.ordinal(of - rank + 1)} of {of}", "", note="1st is the greenest year")

    ctx.add_chart("profile", f"{name} through the year, area of influence", [
        {"name": label, "points": [[seasons.date_label(d), r3(v)] for d, v in zip(c.days, values)]}
        for label, values in ((str(year), area.dates), ("Normal", area.normal_dates), ("Lowest", area.low_dates), ("Highest", area.high_dates))],
        x_label="Date", y_label=name, note=f"Normal, lowest and highest: {normal_years}. Gaps are dates hidden by clouds.")
    by_year, gaps = seasons.yearly(area, 3)
    ctx.add_chart("years", f"Difference from normal, {c.span.rsplit(' ', 1)[0] if ' ' in c.span else 'whole year'}, each year",
                  [{"name": name, "points": by_year}], x_label="Year", y_label=f"{name} difference", kind="bar", note=gaps)
    ctx.add_table("classes", f"Vegetation condition, {c.span}", [{"key": "label", "label": "Condition"}, {"key": "km2", "label": "Area", "unit": "km²"}, {"key": "share", "label": "Share", "unit": "%"}],
                  [{"label": label, "km2": round(s / 100 * float(km2[ok].sum()), 1), "share": round(s, 1)} for (label, _), s in zip(CONDITION, share)],
                  note="0 is the lowest and 100 the highest value of the normal years, for the same place and dates.")
    rows = [{"unit": p.name, "mean": r3(p.value), "normal": r3(p.normal), "diff": r3(p.anomaly), "percent": round(100 * p.anomaly / p.normal, 1) if p.anomaly is not None and p.normal > 0.05 else None,
             "km2": round(p.km2, 1)} for p in c.places[1:]]
    rows.sort(key=lambda x: (x["diff"] is None, x["diff"] or 0))
    ctx.add_table("per_zone", f"{name} per administrative unit, {c.span}", [{"key": "unit", "label": "Unit"}, {"key": "mean", "label": f"Mean {name}"}, {"key": "normal", "label": "Normal"},
                  {"key": "diff", "label": "Difference"}, {"key": "percent", "label": "Difference", "unit": "%"}, {"key": "km2", "label": "Area", "unit": "km²"}], rows)
    ctx.progress(82)
    size = max(0.05, min(0.3, float(np.nanpercentile(np.abs(c.anomaly_map[r, col]), 95)))) if np.isfinite(c.anomaly_map[r, col]).any() else 0.1
    size = round(size, 2)
    ctx.add_raster("anomaly_map", f"{name} against normal, {c.span}", water.map_raster(ctx, c.anomaly_map, c.grid),
                   legend={"type": "ramp", "palette": DIFF, "min": -size, "max": size, "unit": f"{name} difference", "open_max": True})
    ctx.add_raster("condition", f"Vegetation condition, {c.span}", water.map_raster(ctx, c.condition_map, c.grid),
                   legend={"type": "ranges", "breaks": BREAKS, "items": [{"color": color, "label": label} for label, color in CONDITION]})
    ctx.add_raster("index_map", f"{name}, {c.span}", water.map_raster(ctx, c.value_map, c.grid), legend={"type": "ramp", "palette": GREENS, "min": 0, "max": 0.9 if index == "ndvi" else 0.7, "unit": name})
    water.write_csv(ctx, f"{index}_{year}.csv", "Values per date and administrative unit (CSV)", ["place", "date", index, "normal", "lowest", "highest"],
                    [[p.name, seasons.date_label(d), *("" if not np.isfinite(v) else round(float(v), 4) for v in vs)] for p in c.places for d, *vs in zip(c.days, p.dates, p.normal_dates, p.low_dates, p.high_dates)])
    how = "about normal" if abs(area.anomaly) < NEAR else "greener than normal" if area.anomaly > 0 else "less green than normal"
    ctx.summary(f"In {c.span} the vegetation was {how}: mean {name} {area.value:.2f} against {area.normal:.2f} in {normal_years}"
                + (f" ({percent:+.0f}%)" if percent is not None else "") + f". It ranks {seasons.ordinal(of - rank + 1)} of {of} years, 1st being the greenest. "
                f"{share[0] + share[1]:.0f}% of the area is in poor or very poor condition for the season.")
