"""Land surface temperature of a year by day or night, against the normal of earlier years (MODIS Aqua, 1 km)."""
import calendar

import numpy as np

from apps.analysis.data import modis
from apps.analysis.ops import seasons, water
from apps.analysis.render import legend as L

HOT = ["#313695", "#74ADD1", "#FFFFBF", "#FDAE61", "#F46D43", "#A50026"]
DIFF = ["#2166AC", "#92C5DE", "#F7F7F7", "#F4A582", "#B2182B"]
NEAR = 0.5              # °C; differences under this say little


def r1(v):
    return None if v is None or not np.isfinite(v) else round(float(v), 1)


def run(ctx):
    time, year = ctx.params.get("time") or "day", int(ctx.period("year"))
    band = f"lst_{time}"
    base = sorted((int(ctx.period("base_start")), int(ctx.period("base_end"))))
    c = seasons.compare(ctx, band, year, base, seasons.SEASONS[ctx.params.get("season") or "year"])
    normal_years = f"{c.base[0]} to {c.base[-1]}"
    ctx.record_dataset("modis_lst", {"id": "modis_myd11a2", "title": "MODIS Aqua land surface temperature (MYD11A2 v061)", "kind": "raster", "resolution": "1 km",
                                     "reference_date": f"{normal_years}, {year}", "citation": "NASA LP DAAC, MYD11A2 v061 (Wan et al. 2021)", "licence": "Free and open (NASA)"})
    area, when = c.places[0], "Daytime" if time == "day" else "Night-time"
    season = np.array(c.season)
    months = [m for m in seasons.by_month(c.days, modis.BANDS[band].step, np.where(season, area.dates, np.nan), np.where(season, area.normal_dates, np.nan)) if m[1] is not None]
    top = max(months, key=lambda m: m[1])
    rank, of = c.rank
    from_hot = of - rank + 1

    ctx.add_metric("mean", f"{when} land temperature", r1(area.value), "°C", note=f"mean of {c.span}")
    ctx.add_metric("anomaly", "Difference from normal", f"{area.anomaly:+.1f}", "°C", note=f"normal: {r1(area.normal):g} °C, {normal_years}")
    ctx.add_metric("hottest", "Hottest month", calendar.month_name[top[0]], "", note=f"{r1(top[1]):g} °C on average")
    ctx.add_metric("rank", "Rank", f"{seasons.ordinal(from_hot)} of {of}", "", note="1st is the hottest year")
    ctx.add_chart("months", f"{when} land temperature per month, area of influence",
                  [{"name": str(year), "points": [[calendar.month_abbr[m], r1(v)] for m, v, _ in months]}, {"name": "Normal", "points": [[calendar.month_abbr[m], r1(n)] for m, _, n in months]}],
                  x_label="Month", y_label="Temperature", unit="°C", zero=False, note=f"Normal: {normal_years}.")
    by_year, gaps = seasons.yearly(area, 2)
    ctx.add_chart("years", f"Difference from normal, {c.span.rsplit(' ', 1)[0] if ' ' in c.span else 'whole year'}, each year",
                  [{"name": "Difference", "points": by_year}], x_label="Year", y_label="Difference", unit="°C", kind="bar", note=gaps)
    ctx.add_table("values", f"{when} land temperature per month, {year}", [{"key": "month", "label": "Month"}, {"key": "value", "label": str(year), "unit": "°C"}, {"key": "normal", "label": "Normal", "unit": "°C"},
                  {"key": "diff", "label": "Difference", "unit": "°C"}], [{"month": calendar.month_name[m], "value": r1(v), "normal": r1(n), "diff": r1(v - n)} for m, v, n in months])
    rows = [{"unit": p.name, "mean": r1(p.value), "normal": r1(p.normal), "diff": r1(p.anomaly), "km2": round(p.km2, 1)} for p in c.places[1:]]
    rows.sort(key=lambda x: -(x["mean"] if x["mean"] is not None else -99))
    ctx.add_table("per_zone", f"{when} land temperature per administrative unit, {c.span}", [{"key": "unit", "label": "Unit"}, {"key": "mean", "label": "Mean", "unit": "°C"}, {"key": "normal", "label": "Normal", "unit": "°C"},
                  {"key": "diff", "label": "Difference", "unit": "°C"}, {"key": "km2", "label": "Area", "unit": "km²"}], rows)
    ctx.progress(82)
    hot = water.map_raster(ctx, c.value_map, c.grid)
    ctx.add_raster("temperature", f"{when} land temperature, {c.span}", hot, legend=L.ramp(hot.data, HOT, "°C"), unit="°C")
    r, col, _ = seasons.weigh(ctx.area_geojson, c.grid)
    d = np.abs(c.anomaly_map[r, col])
    size = round(max(1.0, min(8.0, float(np.nanpercentile(d, 95)))), 1) if np.isfinite(d).any() else 1.0
    ctx.add_raster("anomaly_map", f"Temperature against normal, {c.span}", water.map_raster(ctx, c.anomaly_map, c.grid),
                   legend={"type": "ramp", "palette": DIFF, "min": -size, "max": size, "unit": "°C", "open_max": True})
    water.write_csv(ctx, f"land_temperature_{time}_{year}.csv", "Values per date and administrative unit (CSV)", ["place", "date", "celsius", "normal"],
                    [[p.name, seasons.date_label(day), *("" if not np.isfinite(v) else round(float(v), 2) for v in vs)] for p in c.places for day, *vs in zip(c.days, p.dates, p.normal_dates)])
    how = "about normal" if abs(area.anomaly) < NEAR else f"{abs(area.anomaly):.1f} °C {'hotter' if area.anomaly > 0 else 'cooler'} than normal ({normal_years})"
    ctx.summary(f"The {when.lower()} land surface averaged {area.value:.1f} °C in {c.span}, {how}. The hottest month was {calendar.month_name[top[0]]} with {top[1]:.1f} °C. "
                f"It ranks {seasons.ordinal(from_hot)} of {of} years, 1st being the hottest. This is the temperature of the ground and plants, not of the air.")
