"""Elevation profile: lowest, highest and mean elevation, area by elevation range, per admin unit."""
import numpy as np

from apps.analysis.ops import terrain
from apps.analysis.render.legend import range_label

TERRAIN = ["#00A35C", "#7BD37A", "#F5FD97", "#C2B078", "#825F55", "#BFADA9", "#FFFFFF"]
AUTO_RANGES = 8    # about this many ranges when the size is automatic
MAX_RANGES = 25    # more rows than this can't be read in a table or a map legend


def _nice_step(span, n):
    """The readable step (1, 2, 2.5 or 5 × a power of ten) nearest to span / n, in whole metres."""
    raw = span / n
    mag = 10 ** np.floor(np.log10(raw)) if raw > 0 else 1
    return max(1.0, float(min((s * mag for s in (1, 2, 2.5, 5, 10)), key=lambda v: abs(v - raw))))


def run(ctx):
    dem = ctx.raster("dem", buffer_m=terrain.DEM_BUFFER_M)  # same clip as the other terrain analyses
    ctx.progress(40)
    inside, sea = terrain.land_mask(ctx, dem)
    vals = np.round(dem.data[inside]) + 0.0   # whole metres: the elevation model isn't more precise than that
    px_m2 = dem.grid.pixel_area_m2
    lo, hi, mean = float(vals.min()), float(vals.max()), float(dem.data[inside].mean())
    digits = terrain.area_digits(vals.size * px_m2 / 1e6)

    # Area in equal elevation ranges, of the chosen size or a readable automatic one
    span = max(hi - lo, 1.0)
    chosen = ctx.params["range_size"]
    step, note = (_nice_step(span, AUTO_RANGES) if chosen == "auto" else float(chosen)), ""
    if span / step > MAX_RANGES:
        step = next(s for s in (25, 50, 100, 250, 500, 1000) if span / s <= MAX_RANGES)
        note = f"Ranges of {chosen} m would make too many rows here, so {step:g} m is used."
        ctx.log(note)
    start = np.floor(lo / step) * step
    edges = start + step * np.arange(max(1, int(np.ceil((hi - start) / step))) + 1)  # one range at least, on flat land
    counts, _ = np.histogram(vals, bins=edges)
    rows = [{"range": range_label(max(a, lo), min(b, max(hi, lo + 1)), "m"), "area_km2": round(c * px_m2 / 1e6, digits),
             "share": round(100 * c / vals.size, 1)} for a, b, c in zip(edges[:-1], edges[1:], counts) if c]
    ctx.progress(65)

    zone_rows, masks = [], []
    for _, _, name, mask in ctx.zone_masks(dem, int(ctx.params.get("zone_level") or 2)):
        z = dem.data[mask & inside]
        if z.size:
            masks.append(mask)
            zone_rows.append({"unit": name, "min": round(float(z.min())), "mean": round(float(z.mean())),
                              "max": round(float(z.max())), "area_km2": round(z.size * px_m2 / 1e6, digits)})
    ctx.progress(80)

    ctx.add_metric("min_elevation", "Lowest elevation", int(lo), "m")
    ctx.add_metric("mean_elevation", "Mean elevation", round(mean), "m")
    ctx.add_metric("max_elevation", "Highest elevation", int(hi), "m")
    ctx.add_table("ranges", "Area by elevation range", [
        {"key": "range", "label": "Elevation"}, {"key": "area_km2", "label": "Area", "unit": "km²"},
        {"key": "share", "label": "Share", "unit": "%"}], rows, note=note)
    ctx.add_table("per_zone", "Elevation per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "min", "label": "Lowest", "unit": "m"},
        {"key": "mean", "label": "Mean", "unit": "m"}, {"key": "max", "label": "Highest", "unit": "m"},
        {"key": "area_km2", "label": "Area", "unit": "km²"}], zone_rows,
        note=terrain.outside_units_note(ctx, inside, masks, px_m2))
    # The legend shows the same ranges as the table
    legend = {"type": "ramp", "palette": TERRAIN, "min": lo, "max": max(hi, lo + 1), "unit": "m", "step": step}
    ctx.add_raster("elevation", "Elevation", dem.like(np.where(inside, dem.data, np.nan)), legend=legend)
    main = max(rows, key=lambda r: r["share"])
    ctx.summary(f"Elevation ranges from {terrain.metres(lo)} m to {terrain.metres(hi)} m, with a mean of "
                f"{terrain.metres(mean)} m. The most common range is {main['range']} ({terrain.percent(main['share'])} of the area).{sea}")
