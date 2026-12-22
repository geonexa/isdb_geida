"""Slope and slope classes from the elevation model, with the steep share per admin unit."""
import numpy as np

from apps.analysis.ops import terrain

# (upper bound, name, colour); the last class has no upper bound. Percent classes follow FAO's slope gradient classes.
DEGREES = [(2, "Flat", "#FFFFB2"), (5, "Gentle", "#FED976"), (10, "Moderate", "#FEB24C"), (15, "Strong", "#FD8D3C"),
           (30, "Steep", "#F03B20"), (None, "Very steep", "#BD0026")]
PERCENT = [(2, "Flat", "#FFFFB2"), (5, "Gentle", "#FED976"), (10, "Moderate", "#FEB24C"), (15, "Strong", "#FD8D3C"),
           (30, "Moderately steep", "#FC4E2A"), (60, "Steep", "#E31A1C"), (None, "Very steep", "#B10026")]


def class_labels(classes, unit):
    lows = [0, *[hi for hi, _, _ in classes if hi is not None]]
    return [f"{name} ({lo}–{hi}{unit})" if hi is not None else f"{name} ({lo}{unit} and more)"
            for lo, (hi, name, _) in zip(lows, classes)]


def run(ctx):
    dem = ctx.raster("dem", buffer_m=terrain.DEM_BUFFER_M)
    ctx.progress(35)
    pct = ctx.params["units"] == "percent"
    unit, classes = ("%", PERCENT) if pct else ("°", DEGREES)
    thr = float(ctx.params["steep_percent" if pct else "steep_threshold"])
    slope = terrain.slope(dem, "percent" if pct else "degrees")
    inside, sea = terrain.land_mask(ctx, dem)
    inside &= slope.valid
    vals = slope.data[inside]
    px_m2 = slope.grid.pixel_area_m2
    digits = terrain.area_digits(vals.size * px_m2 / 1e6)
    mean, steep_share = float(vals.mean()), 100 * float((vals >= thr).mean())
    ctx.progress(55)

    breaks, labels = [hi for hi, _, _ in classes if hi is not None], class_labels(classes, unit)
    class_rows = terrain.class_areas(terrain.classify(slope, breaks), dict(enumerate(labels, start=1)), inside)

    zone_rows, masks = [], []
    for _, _, name, mask in ctx.zone_masks(slope, int(ctx.params.get("zone_level") or 2)):
        z = slope.data[mask & inside]
        if z.size:
            masks.append(mask)
            zone_rows.append({"unit": name, "mean": round(float(z.mean()), 1), "max": round(float(z.max()), 1),
                              "steep_share": round(100 * float((z >= thr).mean()), 1),
                              "area_km2": round(z.size * px_m2 / 1e6, digits)})
    ctx.progress(75)

    ctx.add_metric("mean_slope", "Mean slope", round(mean, 1), unit)
    ctx.add_metric("steep_share", f"Slope of {thr:g}{unit} or more", round(steep_share, 1 if steep_share >= 1 else 2), "% of area")
    ctx.add_table("classes", "Area by slope class", [
        {"key": "label", "label": "Slope class"}, {"key": "area_km2", "label": "Area", "unit": "km²"},
        {"key": "share", "label": "Share", "unit": "%"}], class_rows)
    ctx.add_table("per_zone", "Slope per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "mean", "label": "Mean", "unit": unit},
        {"key": "max", "label": "Highest", "unit": unit},
        {"key": "steep_share", "label": f"Slope of {thr:g}{unit} or more", "unit": "% of area"},
        {"key": "area_km2", "label": "Area", "unit": "km²"}], zone_rows,
        note=terrain.outside_units_note(ctx, inside, masks, px_m2))
    # The map is coloured by the table's classes; the download keeps the slope values
    legend = {"type": "ranges", "breaks": breaks, "unit": "%" if pct else "degrees",
              "items": [{"color": c, "label": lab} for (_, _, c), lab in zip(classes, labels)]}
    ctx.add_raster("slope", "Slope", slope.like(np.where(inside, slope.data, np.nan)), legend=legend)
    main = max(class_rows, key=lambda r: r["share"])
    ctx.summary(f"The mean slope is {mean:.1f}{unit}. Most common class: {main['label'].split(' (')[0].lower()} land "
                f"({terrain.percent(main['share'])} of the area). {terrain.percent(steep_share).capitalize()} of the area "
                f"has a slope of {thr:g}{unit} or more.{sea}")
