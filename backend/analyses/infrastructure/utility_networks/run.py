"""Telecoms, water works and pipelines in and around the area, with the nearest of each and totals per unit (OSM)."""
import numpy as np
import shapely

from apps.analysis.ops import inventory, vector
from apps.analysis.ops.surroundings import SEARCH_KM, UNNAMED, Surroundings, more, place

TELECOM = {"Telecom tower or mast": "#7048E8", "Exchange or data centre": "#C2255C"}
WATER = {"Water works": "#0B4F8A", "Water tower": "#1C7ED6", "Covered reservoir": "#15AABF", "Pumping station": "#0CA678",
         "Wastewater plant": "#8A5A2B"}
WATER_OF = {"water_works": "Water works", "water_tower": "Water tower", "reservoir_covered": "Covered reservoir",
            "pumping_station": "Pumping station", "wastewater_plant": "Wastewater plant"}
PIPES = {"Water": ("#1C7ED6", 2.0), "Sewage and drainage": ("#8A5A2B", 2.0), "Gas": ("#E8890C", 2.4), "Oil and fuel": ("#212529", 2.4),
         "Other or not mapped": ("#868E96", 1.6)}
SUBSTANCE = {"water": "Water", "drinking_water": "Water", "hot_water": "Water", "raw_water": "Water", "sewage": "Sewage and drainage",
             "wastewater": "Sewage and drainage", "rainwater": "Sewage and drainage", "stormwater": "Sewage and drainage", "gas": "Gas",
             "natural_gas": "Gas", "lpg": "Gas", "cng": "Gas", "lng": "Gas", "oil": "Oil and fuel", "fuel": "Oil and fuel",
             "petroleum": "Oil and fuel", "crude_oil": "Oil and fuel", "diesel": "Oil and fuel", "refined_products": "Oil and fuel"}
MAX_ROWS = 60


def telecom_kind(p):
    return "Exchange or data centre" if p.get("telecom") in ("exchange", "data_center") else "Telecom tower or mast"


def pipe_kind(p):
    return SUBSTANCE.get(str(p.get("substance") or "").lower().split(";")[0].strip(), "Other or not mapped")


def run(ctx):
    show = ctx.params.get("networks") or "all"
    around = ctx.params.get("around_km")
    s = Surroundings(ctx, 25 if around is None else around, int(ctx.params.get("zone_level") or 2))
    none = s.found([], [], [])
    with_telecoms, with_water, with_pipes = (show in ("all", x) for x in ("telecoms", "water", "pipelines"))
    telecoms = s.features("telecoms", telecom_kind) if with_telecoms else none
    water = s.features("water_utilities", lambda p: WATER_OF.get(p.get("man_made"))) if with_water else none
    pipes = s.features("pipelines", pipe_kind) if with_pipes else none
    ctx.progress(50)
    near_sites, near_pipes = s.near(telecoms + water), s.near(pipes)
    km_in = s.km_inside(near_pipes)
    km_near = shapely.length(shapely.intersection(near_pipes.geoms, s.reach)) / 1000 if len(near_pipes) else np.zeros(0)
    n_telecom, n_water, pipe_km = len(telecoms.inside), len(water.inside), float(km_in.sum())
    ctx.log(f"In the area and within {s.around_km:g} km: {len(s.near(telecoms)):,} telecom sites, {len(s.near(water)):,} water and "
            f"wastewater works, {float(km_near.sum()):,.1f} km of pipeline")

    # Cards ----------------------------------------------------------------------------------------------------
    if with_telecoms:
        ctx.add_metric("telecoms", "Telecom sites in the area", n_telecom, "", note="towers, masts and exchanges mapped")
        if not n_telecom:
            s.nearest_metric("nearest_telecom", "Nearest telecom site", telecoms)
    if with_water:
        ctx.add_metric("water", "Water and wastewater works in the area", n_water, "", note="works, towers, reservoirs, pumps, treatment")
        if not n_water:
            s.nearest_metric("nearest_water", "Nearest water or wastewater works", water)
    if with_pipes:
        ctx.add_metric("pipeline_km", "Pipelines in the area", round(pipe_km, 1), "km", note="as mapped")
        if not pipe_km:
            s.nearest_metric("nearest_pipeline", "Nearest pipeline", pipes)

    # Tables ---------------------------------------------------------------------------------------------------
    groups = ([(k, telecoms.of(k)) for k in TELECOM] if with_telecoms else []) + ([(k, water.of(k)) for k in WATER] if with_water else [])
    groups += [(f"Pipeline: {k.lower()}", pipes.of(k)) for k in PIPES if len(pipes.of(k))] or ([("Pipeline", pipes)] if with_pipes else [])
    s.nearest_table(groups)
    by_kind = [{"kind": k, "n_in": len(near_sites.of(k).inside), "n": len(near_sites.of(k)), "km_in": None, "km": None}
               for k in (*TELECOM, *WATER) if len(near_sites.of(k))]
    by_kind += [{"kind": f"Pipeline: {k.lower()}", "n_in": None, "n": None, "km_in": round(float(km_in[near_pipes.kinds == k].sum()), 1),
                 "km": round(float(km_near[near_pipes.kinds == k].sum()), 1)} for k in PIPES if (near_pipes.kinds == k).any()]
    ctx.add_table("by_kind", "By type", [
        {"key": "kind", "label": "Type"}, {"key": "n_in", "label": "Number in the area"}, {"key": "n", "label": "In and around"},
        {"key": "km_in", "label": "Length in the area", "unit": "km"}, {"key": "km", "label": "In and around", "unit": "km"}], by_kind,
        note=inventory.OSM_CAVEAT)
    away = {"key": "away", "label": "Distance from the area", "unit": "km"}
    rows = s.rows(near_sites, extra=[("operator", lambda p: p.get("operator", ""))])
    if with_telecoms or with_water:
        ctx.add_table("sites_list", "Telecom, water and wastewater sites", [
            {"key": "name", "label": "Name"}, {"key": "kind", "label": "Type"}, {"key": "operator", "label": "Operator"}, away,
            {"key": "unit", "label": "Unit"}, {"key": "lon", "label": "Longitude"}, {"key": "lat", "label": "Latitude"}],
            rows[:MAX_ROWS], note=more(rows, MAX_ROWS))
    pipe_rows = {}
    for i, p in enumerate(near_pipes.props):
        r = pipe_rows.setdefault((p.get("name") or "", near_pipes.kinds[i], p.get("location") or ""), {
            "name": p.get("name") or UNNAMED, "kind": near_pipes.kinds[i], "location": (p.get("location") or "").replace("_", " "),
            "operator": p.get("operator", ""), "km_in": 0.0, "km": 0.0, "away": np.inf})
        r["km_in"] += float(km_in[i])
        r["km"] += float(km_near[i])
        r["away"] = min(r["away"], float(near_pipes.away[i]))
    pipe_rows = sorted(({**r, "km_in": round(r["km_in"], 1), "km": round(r["km"], 1), "away": round(r["away"], 1)} for r in pipe_rows.values()),
                       key=lambda r: (r["away"], -r["km_in"], -r["km"]))
    if with_pipes:
        ctx.add_table("pipes", "Pipelines", [
            {"key": "name", "label": "Name"}, {"key": "kind", "label": "Carries"}, {"key": "location", "label": "Position"},
            {"key": "km_in", "label": "In the area", "unit": "km"}, {"key": "km", "label": "In and around", "unit": "km"}, away],
            pipe_rows[:MAX_ROWS], note=more(pipe_rows, MAX_ROWS))
    tz, wz, pz = s.count_per_unit(telecoms.inside), s.count_per_unit(water.inside), s.zones.measure(near_pipes.geoms)
    per_zone = [{"unit": name, "telecoms": int(tz[i]), "water": int(wz[i]), "km": round(sum(pz.get(i, {}).values()), 1)}
                for i, gid, name, a in s.zones.rows()]
    per_zone.sort(key=lambda r: (-r["telecoms"], -r["water"], -r["km"], r["unit"]))
    ctx.add_table("per_zone", "Per administrative unit", [
        {"key": "unit", "label": "Unit"}, *([{"key": "telecoms", "label": "Telecom sites"}] if with_telecoms else []),
        *([{"key": "water", "label": "Water and wastewater works"}] if with_water else []),
        *([{"key": "km", "label": "Pipelines", "unit": "km"}] if with_pipes else [])], per_zone)
    ctx.progress(80)

    # Maps -----------------------------------------------------------------------------------------------------
    fit = s.fit(near_sites, near_pipes)
    s.map_sites("sites", "Telecom, water and wastewater sites", near_sites, {**TELECOM, **WATER}, fit=fit, marks=["pipelines_map"] if len(near_pipes) else (),
                facts=[("operator", lambda p: p.get("operator", "")), ("height", lambda p: p.get("height", ""))])
    s.map_lines("pipelines_map", "Pipelines", near_pipes, PIPES, fit=fit,
                facts=[("substance", lambda p: p.get("substance", "")), ("location", lambda p: p.get("location", "")),
                       ("operator", lambda p: p.get("operator", ""))])
    vector.write_csv(ctx.path("utilities.csv"), [{"group": "site", **r} for r in rows] + [{"group": "pipeline", **r} for r in pipe_rows],
                     ["group", "name", "kind", "operator", "location", "km_in", "km", "away", "unit", "lon", "lat", "source"])
    ctx.add_file("csv", "All sites and pipelines (CSV)", ctx.path("utilities.csv"))

    # Summary --------------------------------------------------------------------------------------------------
    parts = [(with_telecoms, n_telecom, f"{n_telecom:,} telecom site{'s' if n_telecom != 1 else ''}", "telecom site", telecoms),
             (with_water, n_water, f"{n_water:,} water or wastewater works", "water or wastewater works", water),
             (with_pipes, pipe_km, f"{pipe_km:,.1f} km of pipeline", "pipeline", pipes)]
    has = [text for on, n, text, *_ in parts if on and n]
    listed = " and ".join([", ".join(has[:-1]), has[-1]] if len(has) > 1 else has)
    text = f"Mapped in the area: {listed}. " if has else ""
    for on, n, _, noun, found in parts:
        if on and not n:
            hit = s.nearest(found)
            text += f"No {noun} {'are' if noun.endswith('works') else 'is'} mapped in the area; " + (f"the nearest is {place(hit)}. " if hit else f"none within {SEARCH_KM} km either. ")
    snap = ctx.snapshot()
    ctx.summary(text + (f"OpenStreetMap of {snap}. " if snap else "")
                + "Many towers, and most buried pipes and cables, aren't in OpenStreetMap: ask the utilities before planning works.")
    ctx.progress(100)
