"""Water stress: actual evapotranspiration against the atmosphere's demand (FAO WaPOR v3 level 1), over time and on the map."""
import numpy as np

from apps.analysis.core.errors import AnalysisError
from apps.analysis.ops import water

CLASSES = [(0, 20, "#A50026"), (20, 40, "#F46D43"), (40, 60, "#FEE08B"), (60, 80, "#A6D96A"), (80, None, "#1A9850")]
SHORTFALL = ["#FFFFCC", "#FFEDA0", "#FED976", "#FEB24C", "#FD8D3C", "#E31A1C", "#800026"]


def label(lo, hi):
    return f"{lo}% or more" if hi is None else f"Under {hi}%" if lo == 0 else f"{lo}–{hi}%"


def run(ctx):
    step, start, end, season = water.settings(ctx)
    crop = ctx.params.get("land") == "crop"
    limit = float(ctx.params.get("limit") or 40)
    use = {s.label: s for s in water.make_steps("AETI", step, start, end, season)}
    demand = {s.label: s for s in water.make_steps("RET", step, start, end, season)}
    labels = [k for k in use if k in demand]
    if not labels:
        raise AnalysisError("There are no periods with both actual and reference evapotranspiration. Choose a longer period.")
    wanted = {"AETI": [use[k] for k in labels], "RET": [demand[k] for k in labels]}
    water.check_size(*wanted.values())
    for p in wanted:
        water.record(ctx, p, wanted[p])
    one, One = water.STEP[step]
    span = labels[0] if len(labels) == 1 else f"{labels[0]} to {labels[-1]}"
    if step == "S":
        span = f"{water.season_name(*season)}, {span}"
    land = "cropland" if crop else "land"

    where = water.places(ctx, int(ctx.params.get("zone_level") or 2))
    used, need, weights, grid = [[] for _ in where], [[] for _ in where], None, None
    for i, arrays, grids in water.read_steps(ctx, wanted):
        eta, ret = arrays["AETI"], arrays["RET"]
        if eta is None or ret is None:
            for a, b in zip(used, need):
                a.append(None)
                b.append(None)
            continue
        if weights is None:
            grid = grids["AETI"]
            keep = water.cropland(ctx, grid) if crop else None
            weights = [water.weigh(g, grid, keep) for _, g in where]
            if not weights[0][2].sum() > 0:
                raise AnalysisError("WorldCover maps no cropland in the area at 300 m. Choose “All land”.")
            sum_use, sum_need, n = np.zeros(grid.shape), np.zeros(grid.shape), np.zeros(grid.shape, "int32")
        ret = water.onto(ret, grids["RET"], grid)
        ok = np.isfinite(eta) & np.isfinite(ret)
        eta, ret = np.where(ok, eta, np.nan), np.where(ok, ret, np.nan)     # both or neither, so shares compare
        for a, b, w in zip(used, need, weights):
            a.append(water.mean_of(eta, w))
            b.append(water.mean_of(ret, w))
        sum_use[ok] += eta[ok]
        sum_need[ok] += ret[ok]
        n[ok] += 1
    known = [k for k in range(len(labels)) if used[0][k] is not None and need[0][k]]
    if not known:
        raise AnalysisError("WaPOR has no evapotranspiration values inside the area for this period.")

    def share(z):
        ks = [k for k in range(len(labels)) if used[z][k] is not None and need[z][k]]
        return (100 * sum(used[z][k] for k in ks) / sum(need[z][k] for k in ks), float(np.mean([need[z][k] - used[z][k] for k in ks]))) if ks else (None, None)

    met, gap = share(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = np.where((n > 0) & (sum_need > 0), 100 * sum_use / sum_need, np.nan)
        short = np.where(n > 0, (sum_need - sum_use) / np.maximum(n, 1), np.nan)
    r, c, km2 = weights[0]
    v, fin = ratio[r, c], np.isfinite(ratio[r, c])
    total = float(km2[fin].sum())
    below = 100 * float(km2[fin & (v < limit)].sum()) / total

    series = [100 * used[0][k] / need[0][k] if k in known else None for k in range(len(labels))]
    ctx.add_metric("met", "Water demand met", round(met), "%", note=span)
    ctx.add_metric("deficit", f"Shortfall per {one}", water.mm(gap), "mm", note="demand not met")
    ctx.add_metric("short_share", f"{land.capitalize()} meeting less than {limit:g}%", round(below), "%", note=f"{below * total / 100:,.0f} km²" if total >= 10 else f"{below * total / 100:.2f} km²")
    worst = min(known, key=lambda k: series[k])
    if len(known) > 1:
        ctx.add_metric("worst", f"Driest {one}", round(series[worst]), "%", note=f"{labels[worst]}, share of the demand met")
        ctx.add_chart("met_series", f"Share of the water demand met, per {one}", [{"name": "Demand met", "points": [[l, None if s is None else round(s, 1)] for l, s in zip(labels, series)]}],
                      x_label=One, y_label="Demand met", unit="%", kind="bar" if len(labels) <= 60 else "line")
    ctx.add_chart("demand_use", f"Demand and use per {one}", [
        {"name": "Demand (reference ET)", "points": [[l, water.mm(b)] for l, b in zip(labels, need[0])]},
        {"name": "Used (actual ET)", "points": [[l, water.mm(a)] for l, a in zip(labels, used[0])]}], x_label=One, y_label="Water", unit="mm")
    ctx.add_table("values", f"Demand and use per {one}", [
        {"key": "period", "label": One}, {"key": "need", "label": "Demand", "unit": "mm"}, {"key": "used", "label": "Used", "unit": "mm"},
        {"key": "gap", "label": "Shortfall", "unit": "mm"}, {"key": "met", "label": "Demand met", "unit": "%"}],
        [{"period": l, "need": water.mm(b), "used": water.mm(a), "gap": water.mm(b - a) if a is not None and b is not None else None,
          "met": None if s is None else round(s)} for l, a, b, s in zip(labels, used[0], need[0], series)])
    rows = []
    for lo, hi, _ in CLASSES:
        k = float(km2[fin & (v >= lo) & (v < (hi if hi is not None else np.inf))].sum())
        rows.append({"label": label(lo, hi), "km2": round(k, 2 if total < 10 else 1), "share": round(100 * k / total, 1)})
    ctx.add_table("classes", f"{land.capitalize()} by share of the demand met", [
        {"key": "label", "label": "Demand met"}, {"key": "km2", "label": "Area", "unit": "km²"}, {"key": "share", "label": "Share", "unit": "%"}], rows)
    zone_rows = []
    for z, (name, _) in list(enumerate(where))[1:]:
        m, g = share(z)
        zr, zc, zk = weights[z]
        zv = ratio[zr, zc]
        zf = np.isfinite(zv)
        zone_rows.append({"unit": name, "met": None if m is None else round(m), "gap": water.mm(g),
                          "short": round(100 * float(zk[zf & (zv < limit)].sum()) / float(zk[zf].sum())) if zf.any() else None})
    zone_rows.sort(key=lambda x: 999 if x["met"] is None else x["met"])
    ctx.add_table("per_zone", "Water stress per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "met", "label": "Demand met", "unit": "%"}, {"key": "gap", "label": f"Shortfall per {one}", "unit": "mm"},
        {"key": "short", "label": f"{land.capitalize()} below {limit:g}%", "unit": "%"}], zone_rows)

    if crop:
        ratio, short = np.where(keep, ratio, np.nan), np.where(keep, short, np.nan)
    ctx.add_raster("met_map", f"Share of the water demand met, {span}", water.map_raster(ctx, ratio, grid), unit="%",
                   legend={"type": "ranges", "breaks": [hi for _, hi, _ in CLASSES[:-1]], "unit": "%", "items": [{"color": col, "label": label(lo, hi)} for lo, hi, col in CLASSES]})
    from apps.analysis.render import legend as L
    deficit = water.map_raster(ctx, short, grid)
    ctx.add_raster("deficit_map", f"Average shortfall per {one}, {span}", deficit, unit="mm", legend=L.ramp(deficit.data, SHORTFALL, "mm"))
    water.write_csv(ctx, f"water_stress_{one}.csv", "All values, per administrative unit (CSV)", ["place", one, "demand_mm", "used_mm", "met_percent"],
                    [[name, l, *("" if x is None else round(x, 2) for x in (b, a)), "" if a is None or not b else round(100 * a / b, 1)]
                     for (name, _), us, ne in zip(where, used, need) for l, a, b in zip(labels, us, ne)])
    ctx.summary(f"The {land} used {met:.0f}% of the water the atmosphere could take up ({span}), a shortfall of {water.mm(gap)} mm per {one}. "
                f"{below:.0f}% of the {land} met less than {limit:g}% of the demand."
                + (f" The driest {one} was {labels[worst]}, with {series[worst]:.0f}%." if len(known) > 1 else "")
                + " The demand is that of well-watered grass: bare, fallow and naturally dry land is always far below it, so compare places and years rather than reading one value as crop loss.")
