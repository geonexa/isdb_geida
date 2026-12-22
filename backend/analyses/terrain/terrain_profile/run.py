"""Elevation and gradient along a line drawn on the map or taken from a project layer."""
import csv
import json

import numpy as np
import shapely
from rasterio.warp import transform as warp
from shapely.geometry import LineString, shape

from apps.analysis.core.errors import AnalysisError
from apps.analysis.ops import profile, terrain

STEP_M = 30                  # one elevation pixel
SMOOTH_M = 150
MIN_CLIMB_M = 5              # smaller ups and downs are noise in the 30 m elevation model
MAX_KM = 300
MIN_M = 100
CHART_POINTS = 400
MAX_SECTIONS = 200
COLORS = ["#2F8F4E", "#E3A008", "#C0392B"]


def project_line(ctx, epsg):
    """(line in the run's UTM zone, a sentence about which line was taken when the layer has several)."""
    if ctx.params["source"] == "draw":
        parts = [LineString(ctx.line("line"))]
    else:
        geoms = [shape(f["geometry"]) for f in ctx.layer("layer")["features"] if f.get("geometry")]
        parts = [g for x in geoms for g in getattr(x, "geoms", [x]) if g.geom_type == "LineString" and not g.is_empty]
        if not parts:
            raise AnalysisError("The chosen layer has no lines.")

    def to_utm(xy):
        x, y = warp("EPSG:4326", f"EPSG:{epsg}", list(xy[:, 0]), list(xy[:, 1]))
        return np.column_stack([x, y])
    parts = [shapely.transform(shapely.force_2d(p), to_utm) for p in parts]
    if len(parts) == 1:
        return parts[0], ""
    merged = shapely.line_merge(shapely.MultiLineString(parts))
    lines = sorted(getattr(merged, "geoms", [merged]), key=lambda g: -g.length)
    if len(lines) == 1:
        return lines[0], ""
    km = sum(g.length for g in lines) / 1000
    return lines[0], (f" The layer has {len(lines):,} separate lines ({km:,.1f} km in all): this is the longest one. "
                      f"Draw a line on the map to follow another route.")


def run(ctx):
    limit = float(ctx.params["limit"])
    line, which = project_line(ctx, ctx.epsg)
    if line.length > MAX_KM * 1000:
        raise AnalysisError(f"The line is {line.length / 1000:,.0f} km long; the longest this analysis takes is {MAX_KM} km. Split it into parts.")
    if line.length < MIN_M:
        raise AnalysisError(f"The line is only {line.length:.0f} m long; draw one of at least {MIN_M} m (the elevation data has 30 m pixels).")

    # Elevation along the line -------------------------------------------------------------------------------------
    dist, pts = profile.stations(line, STEP_M)
    lon, lat = (np.asarray(v) for v in warp(f"EPSG:{ctx.epsg}", "EPSG:4326", list(pts[:, 0]), list(pts[:, 1])))
    pad = 0.005
    dem = ctx.raster("dem", bbox=(lon.min() - pad, lat.min() - pad, lon.max() + pad, lat.max() + pad))
    ctx.progress(50)
    raw = profile.sample(dem, pts)
    if np.isfinite(raw).sum() < 3:
        raise AnalysisError("The elevation model has no values along the line (open sea, or outside the model).")
    elev = profile.smooth(raw, max(1, round(SMOOTH_M / (dist[1] - dist[0]))))
    grad = profile.gradient(dist, elev)
    climb, descent = profile.climb(elev, MIN_CLIMB_M)
    km = dist / 1000
    ctx.progress(65)

    # Gradients ------------------------------------------------------------------------------------------------------
    cls = profile.classes(grad, limit)                      # per interval between two stations: 0, 1, 2 (over the limit), -1 no data
    seg = np.diff(dist)
    labels = [f"Gentle (up to {limit / 2:g}%)", f"Moderate ({limit / 2:g}–{limit:g}%)", f"Over the limit (more than {limit:g}%)"]
    known = seg[cls >= 0].sum()
    rows = [{"label": lab, "km": round(float(seg[cls == k].sum()) / 1000, 2), "share": round(100 * float(seg[cls == k].sum() / known), 1)}
            for k, lab in enumerate(labels)]
    sections = []
    for a, b in sorted(profile.runs((cls == 2) & (grad > 0)) + profile.runs((cls == 2) & (grad < 0))):
        g = grad[a:b]
        peak = float(np.nanmax(np.abs(g)))
        rise = float(elev[b] - elev[a])
        sections.append({"from": round(float(km[a]), 2), "to": round(float(km[b]), 2), "length_m": int(round(float(dist[b] - dist[a]))),
                         "mean": round(float(np.nanmean(np.abs(g))), 1), "max": round(peak, 1), "change": int(round(rise)),
                         "direction": "Uphill" if rise >= 0 else "Downhill"})
    over = rows[2]
    steepest = float(np.nanmax(np.abs(grad)))
    lo, hi = float(np.nanmin(elev)), float(np.nanmax(elev))
    length = float(dist[-1]) / 1000

    ctx.add_metric("length", "Length", round(length, 2 if length < 10 else 1), "km")
    ctx.add_metric("lowest", "Lowest point", int(round(lo)), "m")
    ctx.add_metric("highest", "Highest point", int(round(hi)), "m")
    ctx.add_metric("climb", "Total climb", int(round(climb)), "m")
    ctx.add_metric("descent", "Total descent", int(round(descent)), "m")
    ctx.add_metric("steepest", "Steepest gradient", round(steepest, 1), "%")
    ctx.add_metric("over_limit", f"Steeper than {limit:g}%", over["km"], "km")

    # Chart: evenly spaced points at a readable distance
    step = profile.chart_step(length, CHART_POINTS)
    at = np.arange(0, length + 1e-9, step)
    dec = len(f"{step:g}".partition(".")[2])
    ok = np.isfinite(elev)
    values = np.interp(at, km[ok], elev[ok])
    values[~np.isfinite(np.interp(at, km, np.where(ok, elev, np.nan)))] = np.nan
    ctx.add_chart("profile", "Elevation along the line", [{"name": "Elevation", "points": [
        [f"{x:.{dec}f}", None if not np.isfinite(v) else round(float(v), 1)] for x, v in zip(at, values)]}],
        x_label="Distance from the start (km)", unit="m", zero=False, x_every=profile.chart_ticks(length, step),
        places=[[round(float(a), 6), round(float(b), 6)] for a, b in zip(np.interp(at, km, lon), np.interp(at, km, lat))],
        note="The height scale is stretched, so slopes look steeper than they are.")
    ctx.add_table("gradients", "Length by gradient", [{"key": "label", "label": "Gradient"}, {"key": "km", "label": "Length", "unit": "km"},
                                                      {"key": "share", "label": "Share", "unit": "%"}], rows)
    top = sorted(sorted(sections, key=lambda s: -s["max"])[:MAX_SECTIONS], key=lambda s: s["from"])
    ctx.add_table("steep_sections", f"Sections steeper than {limit:g}%", [
        {"key": "from", "label": "From", "unit": "km"}, {"key": "to", "label": "To", "unit": "km"}, {"key": "length_m", "label": "Length", "unit": "m"},
        {"key": "mean", "label": "Mean gradient", "unit": "%"}, {"key": "max", "label": "Steepest", "unit": "%"},
        {"key": "change", "label": "Height change", "unit": "m"}, {"key": "direction", "label": "Direction"}], top,
        note=(f"The {MAX_SECTIONS} steepest of {len(sections):,} sections." if len(sections) > MAX_SECTIONS else
              "" if sections else f"No section is steeper than {limit:g}%."))
    ctx.progress(80)

    # Map and downloads ------------------------------------------------------------------------------------------------
    coords = [[round(a, 6), round(b, 6)] for a, b in zip(lon.tolist(), lat.tolist())]
    feats = []
    for k in (-1, 0, 1, 2):
        for a, b in profile.runs(cls == k):
            g = np.abs(grad[a:b])
            text = "No elevation data" if k < 0 else f"{labels[k].split(' (')[0]}: {np.nanmean(g):.1f}% on average"
            feats.append((a, {"type": "Feature", "properties": {"name": f"Km {km[a]:.2f}–{km[b]:.2f}", "Gradient": text, "_class": k},
                              "geometry": {"type": "LineString", "coordinates": coords[a:b + 1]}}))
    fc = {"type": "FeatureCollection", "features": [f for _, f in sorted(feats, key=lambda x: x[0])]}
    path = ctx.path("line.geojson")
    path.write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    fit = [float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max())]
    ctx.add_vector("line", "Gradient along the line", path, {"shape": "line", "property": "_class", "color": "#8A8A90", "width": 4, "classes": [
        {"value": k, "color": c, "label": lab, "width": 4} for k, (c, lab) in enumerate(zip(COLORS, labels))]}, fit=fit, marks=["ends"])
    ends = ctx.path("ends.geojson")
    ends.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": n, "Elevation (m)": None if not np.isfinite(elev[i]) else round(float(elev[i])), "_end": n},
         "geometry": {"type": "Point", "coordinates": coords[i]}} for n, i in (("Start", 0), ("End", -1))]}), encoding="utf-8")
    ctx.add_vector("ends", "Start and end", ends, {"shape": "point", "property": "_end", "color": "#0B3B47", "radius": 6, "classes": [
        {"value": "Start", "color": "#0B3B47", "label": "Start"}, {"value": "End", "color": "#C9A25B", "label": "End"}]}, fit=fit)

    with open(ctx.path("profile.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["distance_m", "longitude", "latitude", "elevation_m", "elevation_smoothed_m", "gradient_percent"])
        g_at = np.append(grad, grad[-1])
        for d, (a, b), z, s, g in zip(dist, coords, raw, elev, g_at):
            w.writerow([round(float(d), 1), a, b, *("" if not np.isfinite(v) else round(float(v), 2) for v in (z, s, g))])
    ctx.add_file("csv", "Profile (CSV)", ctx.path("profile.csv"))
    profile.write_gpkg(path, ctx.path("profile.gpkg"))
    ctx.add_file("gpkg", "Line with gradients (GeoPackage)", ctx.path("profile.gpkg"))

    gap = 100 * (1 - known / seg.sum())
    text = (f"The line is {length:,.{2 if length < 10 else 1}f} km long and runs between {terrain.metres(lo)} m and {terrain.metres(hi)} m. From start to end it climbs "
            f"{terrain.metres(climb)} m and descends {terrain.metres(descent)} m in total. ")
    text += (f"{over['km']:g} km ({terrain.percent(over['share'])}) is steeper than {limit:g}%, in {len(sections):,} section{'' if len(sections) == 1 else 's'}; the steepest reaches {steepest:.0f}%."
             if sections else f"No part is steeper than {limit:g}%.")
    if gap >= 0.5:
        text += f" There is no elevation data for {terrain.percent(gap)} of the line."
    ctx.summary(text + which + " The ground is measured at 30 m, without cuttings, embankments or bridges: use a survey for design." + terrain.coarse_note(dem))
