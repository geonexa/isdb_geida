"""Water used by land and crops, by month, year or as an annual average (FAO WaPOR v3 level 1, 300 m): evapotranspiration or one of its parts, with maps."""
import numpy as np

from apps.analysis.core.errors import AnalysisError
from apps.analysis.ops import water

PALETTES = {
    "AETI": water.BLUES,
    "T": ["#F7FCFD", "#CCECE6", "#99D8C9", "#66C2A4", "#41AE76", "#238B45", "#00441B"],
    "E": ["#FFFFE5", "#FEE391", "#FEC44F", "#FE9929", "#EC7014", "#CC4C02", "#662506"],
    "I": ["#FFF7FB", "#D0D1E6", "#A6BDDB", "#74A9CF", "#3690C0", "#0570B0", "#023858"],
}
WORDS = {"AETI": "of water evaporated or was used by plants", "T": "of water passed through plants", "E": "of water evaporated from soil and open water",
         "I": "of rain evaporated from leaves"}
PARTS = {"T": "Transpiration (through plants)", "E": "Evaporation (from soil and water)", "I": "Interception (from wet leaves)"}


def parts(ctx, first, last):
    """The shares of transpiration, evaporation and interception in the years; returns the plants' share (%) or None."""
    wanted = {p: water.make_steps(p, "A", first, last) for p in PARTS}
    if len({len(s) for s in wanted.values()}) != 1:
        return None
    got = {p: [] for p in PARTS}
    for _, arrays, grids in water.read_steps(ctx, wanted, 78, 92):
        for p, a in arrays.items():
            got[p].append(None if a is None else water.mean_of(a, water.weigh(ctx.area_geojson, grids[p])))
    if any(v is None for vals in got.values() for v in vals):
        return None
    depth = {p: float(np.mean(v)) for p, v in got.items()}
    if sum(depth.values()) <= 0:
        return None
    total = sum(depth.values())
    for p in PARTS:
        water.record(ctx, p, wanted[p])
    plants = 100 * depth["T"] / total
    ctx.add_metric("plant_share", "Used by plants", round(plants), "%", note="transpiration, the part that makes crops grow")
    ctx.add_table("parts", "Where the water went, " + (first if first == last else f"average of {first} to {last}"), [
        {"key": "part", "label": "Part"}, {"key": "mm", "label": "Depth", "unit": "mm"}, {"key": "share", "label": "Share", "unit": "%"}],
        [{"part": PARTS[p], "mm": water.mm(depth[p]), "share": round(100 * depth[p] / total, 1)} for p in PARTS])
    return plants


def run(ctx):
    product = ctx.params.get("product") or "AETI"
    text, first, last = water.depth_report(ctx, product, PALETTES[product], WORDS[product])
    if product == "AETI" and ctx.params.get("step") != "M":
        try:
            share = parts(ctx, first, last)
        except AnalysisError as exc:
            ctx.log(f"Parts left out: {exc}")
            share = None
        if share is not None:
            text += f" Plants used {share:.0f}% of it; the rest evaporated from soil, open water and wet leaves."
    ctx.progress(95)
    ctx.summary(text + " Modelled from satellite images at 300 m, so small fields are mixed with their surroundings.")
