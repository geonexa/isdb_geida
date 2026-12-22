"""Hillshade: shaded relief for maps and reports, with local relief per admin unit."""
import numpy as np

from apps.analysis.ops import terrain


def run(ctx):
    dem = ctx.raster("dem", buffer_m=terrain.DEM_BUFFER_M)
    ctx.progress(35)
    az, alt, z = float(ctx.params["azimuth"]), float(ctx.params["altitude"]), float(ctx.params["z_factor"])
    shade = terrain.hillshade(dem, az, alt, z)
    inside, sea = terrain.land_mask(ctx, dem)
    vals = dem.data[inside]
    relief = float(vals.max() - vals.min())
    ctx.progress(60)

    zone_rows, masks = [], []
    for _, _, name, mask in ctx.zone_masks(dem, int(ctx.params.get("zone_level") or 2)):
        v = dem.data[mask & inside]
        if v.size:
            masks.append(mask)
            zone_rows.append({"unit": name, "lowest": round(float(v.min())), "highest": round(float(v.max())),
                              "relief": round(float(v.max() - v.min()))})
    ctx.progress(75)

    ctx.add_metric("relief", "Height difference (highest minus lowest)", round(relief), "m")
    ctx.add_table("per_zone", "Relief per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "lowest", "label": "Lowest", "unit": "m"},
        {"key": "highest", "label": "Highest", "unit": "m"}, {"key": "relief", "label": "Difference", "unit": "m"}], zone_rows,
        note=terrain.outside_units_note(ctx, inside, masks, dem.grid.pixel_area_m2))
    title = "Hillshade" + (f" (×{z:g} vertical)" if z != 1 else "")
    ctx.add_raster("hillshade", title, shade.like(np.where(inside, shade.data, np.nan)), legend="legend.yaml")
    ctx.summary(f"The land rises {relief:,.0f} m from its lowest point ({terrain.metres(vals.min())} m) to its highest "
                f"({terrain.metres(vals.max())} m). The map is shaded with the sun at {az:g}° from north, {alt:g}° above "
                f"the horizon{f', and heights exaggerated ×{z:g}' if z != 1 else ''}.{sea}")
