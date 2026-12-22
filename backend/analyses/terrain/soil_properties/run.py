"""Soil texture, pH, organic carbon and fertility from SoilGrids 2.0, by depth and per admin unit."""
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from django.contrib.gis.geos import GEOSGeometry

from apps.analysis.core.errors import AnalysisError
from apps.analysis.data import get_dataset
from apps.analysis.data.soil import DEPTHS, PROPERTIES
from apps.analysis.ops import soil, terrain

LAYERED = [p for p in PROPERTIES if p != "ocs"]                 # the carbon stock has one layer, 0–30 cm
RANGES = {"topsoil": (["0-5", "5-15", "15-30"], "0–30 cm"), "subsoil": (["30-60", "60-100"], "30–100 cm"),
          "rootzone": (["0-5", "5-15", "15-30", "30-60", "60-100"], "0–100 cm")}
CERTAINTY = ["phh2o", "soc", "clay"]                            # properties reported with their low and high estimates
READERS = 8
FINE_MAX_PIXELS = 400_000                                       # above this, pixels are split 4 × 4 instead of 10 × 10
PALETTES = {"clay": ["#FFF5EB", "#FD8D3C", "#7F2704"], "sand": ["#FFFFE5", "#FEC44F", "#993404"], "silt": ["#F7FCF0", "#7BCCC4", "#084081"],
            "nitrogen": ["#F7FCF5", "#74C476", "#00441B"], "cec": ["#FCFBFD", "#9E9AC8", "#3F007D"], "cfvo": ["#F7F7F7", "#969696", "#252525"],
            "bdod": ["#FFF7F3", "#FA9FB5", "#7A0177"], "ocs": ["#FFF7DC", "#96703F", "#2E1F12"]}


def mean(values, weights):
    """Weighted mean of the pixels with data, or None."""
    ok = np.isfinite(values) & (weights > 0)
    w = weights[ok]
    return float((values[ok] * w).sum(dtype="float64") / w.sum(dtype="float64")) if w.size else None


def spread(values, weights):
    """The values 10 % and 90 % of the land lie below."""
    ok = np.isfinite(values) & (weights > 0)
    v, w = values[ok], weights[ok].astype("float64")
    order = np.argsort(v)
    share = np.cumsum(w[order]) / w.sum()
    return [float(v[order][min(np.searchsorted(share, q), v.size - 1)]) for q in (0.1, 0.9)]


def rnd(prop, v):
    if v is None:
        return None
    digits = PROPERTIES[prop][3]
    return round(v, digits) if digits else int(round(v))


def class_rows(classes, labels, weights, px_km2):
    ok = np.isfinite(classes) & (weights > 0)
    area = np.bincount(classes[ok].astype(int), weights=weights[ok], minlength=max(labels) + 1) * px_km2
    total = area.sum()
    digits = terrain.area_digits(total)
    return [{"label": lab, "area_km2": round(float(area[k]), digits), "share": round(100 * float(area[k] / total), 1)}
            for k, lab in labels.items()]


def run(ctx):
    ds = get_dataset(ctx.manifest["inputs"]["required"][0]["default"])
    intervals, depth_label = RANGES[ctx.params["depth"]]
    bbox = ctx.bbox(500)

    # Read ------------------------------------------------------------------------------------------------------
    jobs = [(p, d, "mean") for p in LAYERED for d in DEPTHS] + [("ocs", "0-30", "mean")]
    jobs += [(p, d, q) for p in CERTAINTY for d in intervals for q in ("Q0.05", "Q0.95")]
    ctx.log(f"SoilGrids 2.0: reading {len(jobs)} maps at 250 m")
    maps, done = {}, 0
    with ThreadPoolExecutor(READERS) as pool:                   # threads only read files: no database work in them
        for job, r in zip(jobs, pool.map(lambda j: ds.read(j[0], j[1], bbox, ctx.iso3, j[2]), jobs)):
            maps[job], done = r, done + 1
            if done % 10 == 0:
                ctx.progress(5 + 60 * done / len(jobs))
    ctx.record_dataset(ds.id, ds.describe())
    ref = maps[("clay", "0-5", "mean")]
    ctx.set_grid(ref.grid)
    grid, px_km2 = ref.grid, ref.grid.pixel_area_m2 / 1e6

    def at_depth(prop, stat="mean"):
        if prop == "ocs":
            return maps[("ocs", "0-30", stat)].data
        return soil.depth_mean([maps[(prop, d, stat)].data for d in intervals], [DEPTHS[d] for d in intervals])

    # Weights: the share of each pixel inside the area, where every property has data ---------------------------------
    factor = 10 if ref.data.size <= FINE_MAX_PIXELS else 4
    epsg = int(grid.crs.split(":")[-1])
    inside = grid.coverage(ctx.area_in(epsg), factor)
    props = {p: at_depth(p) for p in LAYERED}
    has_data = np.logical_and.reduce([np.isfinite(v) for v in props.values()])
    weights = np.where(has_data, inside, 0)
    area_km2, soil_km2 = float(inside.sum()) * px_km2, float(weights.sum()) * px_km2
    if not soil_km2:
        raise AnalysisError("SoilGrids has no soil data inside the area of influence (it leaves out water, ice, bare rock and dense cities).")
    missing = 100 * (1 - soil_km2 / area_km2)
    ctx.progress(70)

    # Figures ----------------------------------------------------------------------------------------------------
    tex = soil.texture(props["sand"], props["silt"], props["clay"])
    names = {k: n for k, (n, _) in soil.TEXTURES.items()}
    tex_rows = [r for r in class_rows(tex, names, weights, px_km2) if r["area_km2"] > 0]
    main = max(tex_rows, key=lambda r: r["share"])
    ph_class = np.where(np.isfinite(props["phh2o"]), np.digitize(props["phh2o"], soil.PH_BREAKS), np.nan)
    ph_rows = class_rows(ph_class, dict(enumerate(lab for lab, _ in soil.PH_CLASSES)), weights, px_km2)
    ph, soc = mean(props["phh2o"], weights), mean(props["soc"], weights)
    stock_map = at_depth("ocs")
    stock = mean(stock_map, inside)

    ctx.add_metric("texture", "Main soil texture", main["label"], "")
    ctx.add_metric("ph", f"Mean pH, {depth_label}", round(ph, 1), "")
    ctx.add_metric("organic_carbon", f"Organic carbon, {depth_label}", round(soc, 1), "g/kg")
    if stock is None:
        raise AnalysisError("SoilGrids has no carbon stock inside the area of influence.")
    ctx.add_metric("carbon_stock", "Carbon stock, 0–30 cm", int(round(stock)), "t/ha")

    # With depth ---------------------------------------------------------------------------------------------------
    profile = {p: {d: mean(maps[(p, d, "mean")].data, weights) for d in DEPTHS} for p in LAYERED}
    label = {d: f"{d.replace('-', '–')} cm" for d in DEPTHS}
    ctx.add_chart("texture_depth", "Sand, silt and clay by depth",
                  [{"name": PROPERTIES[p][0], "points": [[label[d], rnd(p, profile[p][d])] for d in DEPTHS]} for p in ("sand", "silt", "clay")],
                  x_label="Depth", unit="%")
    ctx.add_chart("carbon_depth", "Organic carbon by depth",
                  [{"name": "Organic carbon", "points": [[label[d], rnd("soc", profile["soc"][d])] for d in DEPTHS]}],
                  x_label="Depth", unit="g/kg", kind="bar")
    ctx.add_table("texture_classes", f"Area by soil texture, {depth_label}", [
        {"key": "label", "label": "Texture"}, {"key": "area_km2", "label": "Area", "unit": "km²"},
        {"key": "share", "label": "Share", "unit": "%"}], sorted(tex_rows, key=lambda r: -r["share"]))
    ctx.add_table("ph_classes", f"Area by pH, {depth_label}", [
        {"key": "label", "label": "pH"}, {"key": "area_km2", "label": "Area", "unit": "km²"},
        {"key": "share", "label": "Share", "unit": "%"}], ph_rows)
    ctx.add_table("by_depth", "Soil properties by depth", [
        {"key": "property", "label": "Property"}, {"key": "unit", "label": "Unit"},
        *[{"key": f"d{d.replace('-', '_')}", "label": label[d]} for d in DEPTHS]],
        [{"property": PROPERTIES[p][0], "unit": PROPERTIES[p][1] or "–", **{f"d{d.replace('-', '_')}": rnd(p, profile[p][d]) for d in DEPTHS}}
         for p in LAYERED], note="Mean over the area.")

    rows = []
    for p in CERTAINTY:
        lo, hi = spread(props[p], weights)
        rows.append({"property": PROPERTIES[p][0], "unit": PROPERTIES[p][1] or "–", "mean": rnd(p, mean(props[p], weights)),
                     "varies": f"{rnd(p, lo)}–{rnd(p, hi)}" if rnd(p, lo) != rnd(p, hi) else str(rnd(p, lo)),
                     "low": rnd(p, mean(at_depth(p, "Q0.05"), weights)), "high": rnd(p, mean(at_depth(p, "Q0.95"), weights))})
    ctx.add_table("certainty", f"How certain the estimates are, {depth_label}", [
        {"key": "property", "label": "Property"}, {"key": "unit", "label": "Unit"}, {"key": "mean", "label": "Mean"},
        {"key": "varies", "label": "Across most of the area"}, {"key": "low", "label": "Low estimate"}, {"key": "high", "label": "High estimate"}], rows,
        note="Across most of the area: leaves out the lowest and highest tenth of the land. Low and high estimate: the mean of "
             "SoilGrids' 90% range at each place. A wide range means a field soil survey matters more.")
    ctx.progress(80)

    # Per admin unit ---------------------------------------------------------------------------------------------
    zone_rows, masks = [], []
    for _, _, name, gj in ctx.zones(int(ctx.params.get("zone_level") or 2)):
        geom = GEOSGeometry(json.dumps(gj), srid=4326).transform(epsg, clone=True)
        z = np.where(has_data, grid.coverage(json.loads(geom.geojson), factor), 0)
        masks.append(z)
        if not z.any():
            continue
        t = np.bincount(tex[z > 0].astype(int), weights=z[z > 0])
        zone_rows.append({"unit": name, "texture": names[int(t.argmax())], "ph": rnd("phh2o", mean(props["phh2o"], z)),
                          "soc": rnd("soc", mean(props["soc"], z)), "stock": rnd("ocs", mean(stock_map, z)),
                          "nitrogen": rnd("nitrogen", mean(props["nitrogen"], z)), "cec": rnd("cec", mean(props["cec"], z)),
                          "area_km2": round(float(z.sum()) * px_km2, terrain.area_digits(soil_km2))})
    left = soil_km2 - sum(float(m.sum()) for m in masks) * px_km2
    note = (f"{left:,.{terrain.area_digits(soil_km2)}f} km² of the area ({terrain.percent(100 * left / soil_km2)}) is outside the administrative "
            f"units of {ctx.project.country_name or 'the country'} and isn't in this table.") if left > 0.01 * soil_km2 else ""
    ctx.add_table("per_zone", f"Soil per administrative unit, {depth_label}", [
        {"key": "unit", "label": "Unit"}, {"key": "texture", "label": "Main texture"}, {"key": "ph", "label": "pH"},
        {"key": "soc", "label": "Organic carbon", "unit": "g/kg"}, {"key": "stock", "label": "Carbon stock, 0–30 cm", "unit": "t/ha"},
        {"key": "nitrogen", "label": "Nitrogen", "unit": "g/kg"}, {"key": "cec", "label": "Nutrient-holding capacity", "unit": "cmol/kg"},
        {"key": "area_km2", "label": "Area", "unit": "km²"}], zone_rows, note=note)

    # Maps -------------------------------------------------------------------------------------------------------
    # Pixels mostly inside the area; every touched pixel where the site is smaller than a few of them.
    shown = inside >= 0.5 if (inside >= 0.5).sum() >= 50 else inside > 0

    def show(data):
        return ref.like(np.where(shown, data, np.nan))
    used = {r["label"] for r in tex_rows}
    ctx.add_raster("texture_map", f"Soil texture, {depth_label}", show(tex), mask_to_area=False, legend={
        "type": "classes", "items": [{"value": k, "color": c, "label": n} for k, (n, c) in soil.TEXTURES.items() if n in used]})
    ctx.add_raster("ph_map", f"pH, {depth_label}", show(props["phh2o"]), mask_to_area=False, legend={
        "type": "ranges", "breaks": soil.PH_BREAKS, "items": [{"label": lab, "color": c} for lab, c in soil.PH_CLASSES]})
    ctx.add_raster("carbon_map", f"Organic carbon, {depth_label}", show(props["soc"]), mask_to_area=False, legend={
        "type": "ranges", "breaks": soil.SOC_BREAKS, "unit": "g/kg", "items": [{"label": lab, "color": c} for lab, c in soil.SOC_CLASSES]})
    extra = ctx.params.get("extra_map") or "none"
    if extra != "none":
        from apps.analysis.render import legend as L
        data = show(at_depth(extra))
        name, unit = PROPERTIES[extra][:2]
        ctx.add_raster("extra", name if extra == "ocs" else f"{name}, {depth_label}", data, mask_to_area=False,
                       legend=L.ramp(data.data, palette=PALETTES[extra], unit=unit))

    ph_main = max(ph_rows, key=lambda r: r["share"])
    gap = (f" SoilGrids has no soil data for {terrain.percent(missing)} of the area (water, ice, bare rock or dense cities)." if missing >= 1 else "")
    small = " The site is small next to SoilGrids' 250 m pixels, so the figures describe its surroundings too." if area_km2 < 1 else ""
    ctx.summary(f"At {depth_label}, the most common soil texture is {main['label'].lower()} ({terrain.percent(main['share'])} of the land). The mean pH "
                f"is {ph:.1f}; most land is {ph_main['label'].split(' (')[0].lower()} ({terrain.percent(ph_main['share'])}). Organic carbon averages {soc:.1f} g/kg, and the "
                f"top 30 cm holds about {stock:.0f} t of carbon per hectare. These are modelled estimates: test the soil before design.{gap}{small}")
