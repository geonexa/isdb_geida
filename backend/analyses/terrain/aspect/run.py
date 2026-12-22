"""Aspect: the direction slopes face, by area, overall and per admin unit."""
import numpy as np

from apps.analysis.ops import terrain

LABELS = {0: "Flat", **{k: label for k, (label, _, _) in enumerate(terrain.ASPECT_CLASSES, start=1)}}
TROPICS = 23.4   # between the tropics the sun passes overhead: the sunnier side changes with the season


def _main_direction(classes, mask):
    """(label, share of the sloping land in %) of the most common direction, or (None, 0) without slopes."""
    counts = np.bincount(classes.data[mask].astype(int), minlength=9)[1:]
    if not counts.sum():
        return None, 0.0
    k = int(counts.argmax())
    return LABELS[k + 1], 100 * counts[k] / counts.sum()


def run(ctx):
    dem = ctx.raster("dem", buffer_m=terrain.DEM_BUFFER_M)
    ctx.progress(35)
    flat = float(ctx.params["flat_threshold"])
    classes = terrain.aspect_classes(terrain.aspect(dem, flat), terrain.slope(dem), flat)
    inside, sea = terrain.land_mask(ctx, dem)
    inside &= classes.valid
    classes.data[~inside] = np.nan
    rows = terrain.class_areas(classes, LABELS, inside)
    n, n_flat = int(inside.sum()), int((classes.data[inside] == 0).sum())
    for r in rows:
        on = int((classes.data[inside] == r["class"]).sum())
        r["slope_share"] = round(100 * on / (n - n_flat), 1) if r["class"] and n > n_flat else None
    main, main_share = _main_direction(classes, inside)
    flat_share = 100 * n_flat / n
    # The side facing the equator gets more sun: south in the northern hemisphere, north in the southern
    lat = ctx.area.centroid.y
    side = "south" if lat >= 0 else "north"
    names = tuple(s.format(side.capitalize()) for s in ("{}", "{}-east", "{}-west"))
    sunny = 100 * sum(int((classes.data[inside] == k).sum()) for k, lab in LABELS.items() if lab in names) / n
    ctx.progress(60)

    zone_rows, masks, px_m2 = [], [], classes.grid.pixel_area_m2
    digits = terrain.area_digits(n * px_m2 / 1e6)
    for _, _, name, mask in ctx.zone_masks(classes, int(ctx.params.get("zone_level") or 2)):
        m = mask & inside
        if m.any():
            masks.append(mask)
            zone_rows.append({"unit": name, "main": _main_direction(classes, m)[0] or "Flat",
                              "flat_share": round(100 * float((classes.data[m] == 0).mean()), 1),
                              "area_km2": round(m.sum() * px_m2 / 1e6, digits)})
    ctx.progress(80)

    ctx.add_metric("main_direction", "Slopes mostly face", main or "No slopes", "")
    ctx.add_metric("flat_share", f"Flat (slope under {flat:g}°)", round(flat_share, 1), "% of area")
    ctx.add_metric("equator_facing_share", f"Facing {side}, {side}-east or {side}-west", round(sunny, 1), "% of area")
    ctx.add_table("directions", "Area by direction faced", [
        {"key": "label", "label": "Faces"}, {"key": "area_km2", "label": "Area", "unit": "km²"},
        {"key": "share", "label": "Share of area", "unit": "%"},
        {"key": "slope_share", "label": "Share of sloping land", "unit": "%"}], rows)
    ctx.add_table("per_zone", "Aspect per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "main", "label": "Slopes mostly face"},
        {"key": "flat_share", "label": "Flat", "unit": "%"}, {"key": "area_km2", "label": "Area", "unit": "km²"}], zone_rows,
        note=terrain.outside_units_note(ctx, inside, masks, px_m2))
    ctx.add_raster("aspect", "Aspect", classes, legend="legend.yaml")
    if main is None:
        ctx.summary(f"The whole area is flat (slopes under {flat:g}°), so it faces no direction.{sea}")
        return
    sun = ("Between the tropics the sunnier side changes with the season." if abs(lat) < TROPICS
           else f"Slopes facing {side} get the most sun here.")
    flat_text = (f"{terrain.percent(flat_share).capitalize()} of the area is flat (slopes under {flat:g}°). "
                 if n_flat else "")
    ctx.summary(f"{flat_text}The sloping land most often faces {main.lower()} "
                f"({terrain.percent(main_share)} of it). {sun}{sea}")
