"""Power grid and power plants in and around the area: lines by voltage, substations, plants by fuel and capacity (OSM, WRI)."""
import re

import numpy as np
import shapely

from apps.analysis.data import sites
from apps.analysis.data.base import DatasetUnavailable
from apps.analysis.ops import inventory, vector
from apps.analysis.ops.surroundings import SEARCH_KM, Surroundings, more, place

# kind -> (colour, line width), highest voltage first
LINES = {"200 kV and above": ("#7A0177", 3.0), "60 to 199 kV": ("#E31A1C", 2.4), "1 to 59 kV": ("#FD8D3C", 1.8),
         "Main line, voltage not mapped": ("#B45309", 1.8), "Minor line, voltage not mapped": ("#A8A29E", 1.2),
         "Below 1 kV": ("#94A3B8", 1.0)}
HIGH = ("200 kV and above", "60 to 199 kV")
STATIONS = {"Substation": "#1D4ED8", "Transformer": "#93C5FD"}
FUELS = {"Hydro": "#1C7ED6", "Solar": "#F59F00", "Wind": "#15AABF", "Gas": "#E8590C", "Oil or diesel": "#5F3DC4", "Coal": "#212529",
         "Biomass or waste": "#2B8A3E", "Geothermal": "#C2255C", "Nuclear": "#D6336C", "Other or not stated": "#868E96"}
FUEL_OF = {"hydro": "Hydro", "solar": "Solar", "wind": "Wind", "gas": "Gas", "oil": "Oil or diesel", "diesel": "Oil or diesel",
           "gasoline": "Oil or diesel", "petcoke": "Oil or diesel", "coal": "Coal", "biomass": "Biomass or waste",
           "biofuel": "Biomass or waste", "biogas": "Biomass or waste", "waste": "Biomass or waste", "geothermal": "Geothermal",
           "nuclear": "Nuclear"}
OTHER = "Other or not stated"
BANDS_KM = (1, 5, 10, 20)
MAX_ROWS = 40


def volts(p):
    """The highest voltage of a line or substation in volts, None if it isn't mapped."""
    found = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", str(p.get("voltage") or "").replace(",", ""))]
    if not found:
        return None
    v = max(found)
    # Main lines are never below 1,000 V: 220 there is a voltage typed in kV.
    return v * 1000 if v < 1000 and p.get("power") in ("line", "substation") else v


def line_kind(p):
    v = volts(p)
    if v is None:
        return "Main line, voltage not mapped" if p.get("power") == "line" else "Minor line, voltage not mapped"
    return ("200 kV and above" if v >= 200_000 else "60 to 199 kV" if v >= 60_000 else "1 to 59 kV" if v >= 1000 else "Below 1 kV")


def station_kind(p):
    return {"substation": "Substation", "transformer": "Transformer"}.get(p.get("power"))


def fuel(text):
    return FUEL_OF.get(re.split(r"[;,]", str(text or "").lower())[0].strip(), OTHER)


def megawatts(text):
    """'42 MW', '100MW', '0.5 kW' -> MW; None for 'yes' or nothing."""
    m = re.search(r"([\d.]+)\s*([kMG])W", str(text or "").replace(",", "."), re.I)
    if not m:
        return None
    try:
        return float(m[1]) * {"k": 0.001, "m": 1.0, "g": 1000.0}[m[2].lower()]
    except ValueError:
        return None


def _word(name):
    """The first long word of a plant's name, to tell the same plant in two lists."""
    return next((w for w in re.findall(r"\w+", (name or "").lower()) if len(w) >= 4), "")


def merge_plants(s, mapped, listed):
    """The plants of OpenStreetMap plus those only the WRI list has. A listed plant is taken for a mapped one within
    5 km with the same fuel, or within 30 km with the same name, and then only fills in what isn't mapped."""
    extra, used = [], set()
    if len(mapped) and len(listed):
        apart = shapely.distance(listed.geoms[:, None], mapped.geoms[None, :]) / 1000
    for i, p in enumerate(listed.props):
        match = None
        for j in (np.argsort(apart[i]).tolist() if len(mapped) else []):
            if apart[i, j] > 30:
                break
            q = mapped.props[j]
            same_fuel = OTHER in (listed.kinds[i], mapped.kinds[j]) or listed.kinds[i] == mapped.kinds[j]
            same_name = _word(p["name"]) and _word(p["name"]) == _word(q["name"])
            if j not in used and same_fuel and (apart[i, j] <= 5 or same_name):
                match = j
                break
        if match is None:
            extra.append(i)
            continue
        used.add(match)
        q = mapped.props[match]
        if q["mw"] is None:
            q["mw"], q["capacity_from"] = p["mw"], "WRI"
        q["name"] = q["name"] or p["name"]
        if mapped.kinds[match] == OTHER:
            mapped.kinds[match] = listed.kinds[i]
    return mapped + listed.pick(np.isin(np.arange(len(listed)), extra))


def run(ctx):
    near_km = float(ctx.params.get("near_km") or 5)
    around = ctx.params.get("around_km")
    s = Surroundings(ctx, 50 if around is None else around, int(ctx.params.get("zone_level") or 2))
    lines = s.features("power_lines", line_kind)
    ctx.progress(35)
    stations = s.features("power_assets", station_kind)
    plants = s.features("power_assets", lambda p: fuel(p.get("plant:source")) if p.get("power") == "plant" else None)
    plants.props = [{"name": p.get("name") or "", "mw": megawatts(p.get("plant:output:electricity")), "osm_id": p.get("osm_id", ""),
                     "source": "OpenStreetMap"} for p in plants.props]
    try:
        listed = [{**r, "source": "WRI"} for r in sites.power_plants(log=ctx.log)]
        ctx.record_dataset("sites:power_plants", sites.describe("power_plants"))
        w, so, e, n = s.bbox
        listed = s.sites([r for r in listed if w <= r["lon"] <= e and so <= r["lat"] <= n], lambda r: fuel(r["fuel"]))
        plants = merge_plants(s, plants, listed)
    except DatasetUnavailable as exc:
        ctx.log(f"{exc} Only the plants mapped in OpenStreetMap are listed.")
    ctx.progress(50)

    near, near_stations, near_plants = s.near(lines), s.near(stations), s.near(plants)
    km_in = s.km_inside(near)
    total_km = float(km_in.sum())
    high = lines.of(*HIGH)
    substations = stations.of("Substation")
    ctx.log(f"In the area and within {s.around_km:g} km: {len(near):,} line segments, {len(near_stations.of('Substation')):,} substations, "
            f"{len(near_plants):,} power plants")

    # How close the grid is ------------------------------------------------------------------------------------
    # Lines a little outside count too: the nearest line may be across the border of the area.
    around_lines = lines.geoms[lines.away <= near_km]
    served = shapely.union_all(shapely.buffer(around_lines, near_km * 1000, quad_segs=4)) if len(around_lines) else None
    served_km2 = float(shapely.area(shapely.intersection(served, s.area))) / 1e6 if served is not None else 0.0
    served_z = s.zones.measure(np.array([served], dtype=object)) if served is not None else {}
    places = ctx.try_features("places", ctx.bbox(buffer_m=100))
    towns = places.subset(shapely.intersects(places.geoms, s.area)) if places is not None and len(places) else None
    place_away = vector.nearest(towns.geoms, lines.geoms)[1] / 1000 if towns is not None else np.zeros(0)
    ctx.progress(70)

    # Cards ----------------------------------------------------------------------------------------------------
    ctx.add_metric("line_km", "Power lines in the area", round(total_km, 1), "km", note="as mapped")
    if not total_km:
        s.nearest_metric("nearest_line", "Nearest power line", lines)
    s.nearest_metric("nearest_high", "Nearest high-voltage line", high, note="60 kV or more")
    s.nearest_metric("nearest_substation", "Nearest substation", substations)
    s.nearest_metric("nearest_plant", "Nearest power plant", plants)
    ctx.add_metric("near_area", f"Land within {near_km:g} km of a line", round(100 * served_km2 / s.area_km2) if s.area_km2 else 0, "%")
    if len(place_away):
        ctx.add_metric("near_places", f"Settlements within {near_km:g} km of a line", round(100 * float((place_away <= near_km).mean())), "%",
                       note=f"{int((place_away <= near_km).sum()):,} of {len(place_away):,} mapped settlements")

    # Tables ---------------------------------------------------------------------------------------------------
    s.nearest_table([("Power line", lines), ("High-voltage line (60 kV or more)", high), ("Substation", substations), ("Power plant", plants)])
    km_near = shapely.length(shapely.intersection(near.geoms, s.reach)) / 1000 if len(near) else np.zeros(0)
    ctx.add_table("by_voltage", "Power lines by voltage", [
        {"key": "kind", "label": "Voltage"}, {"key": "km_in", "label": "In the area", "unit": "km"},
        {"key": "km", "label": "In and around", "unit": "km"}],
        [{"kind": k, "km_in": round(float(km_in[near.kinds == k].sum()), 1), "km": round(float(km_near[near.kinds == k].sum()), 1)}
         for k in LINES if (near.kinds == k).any()], note=inventory.OSM_CAVEAT.replace("Counts are of mapped features", "Lengths are of mapped lines"))
    away = {"key": "away", "label": "Distance from the area", "unit": "km"}
    where = [{"key": "unit", "label": "Unit"}, {"key": "lon", "label": "Longitude"}, {"key": "lat", "label": "Latitude"}]
    plant_rows = s.rows(near_plants, extra=[("mw", lambda p: round(p["mw"], 2) if p["mw"] else None), ("from", lambda p: p["source"])])
    ctx.add_table("plants", "Power plants", [
        {"key": "name", "label": "Name"}, {"key": "kind", "label": "Fuel"}, {"key": "mw", "label": "Capacity", "unit": "MW"}, away, *where,
        {"key": "from", "label": "Source"}], plant_rows[:MAX_ROWS], note=more(plant_rows, MAX_ROWS))
    if len(near_plants):
        by_fuel = []
        for k in FUELS:
            mine = near_plants.of(k)
            if len(mine):
                known = [p["mw"] for p in mine.props if p["mw"]]
                by_fuel.append({"kind": k, "n": len(mine), "mw": round(sum(known), 1) if known else None, "known": len(known)})
        ctx.add_table("by_fuel", "Power plants by fuel", [
            {"key": "kind", "label": "Fuel"}, {"key": "n", "label": "Plants"}, {"key": "mw", "label": "Capacity", "unit": "MW"},
            {"key": "known", "label": "Plants with a known capacity"}], by_fuel)
    kv = lambda p: round(volts(p) / 1000, 1) if volts(p) else None  # noqa: E731
    station_rows = s.rows(near_stations, extra=[("kv", kv), ("operator", lambda p: p.get("operator", ""))])
    shown = [r for r in station_rows if r["kind"] == "Substation"]
    ctx.add_table("substations", "Substations", [
        {"key": "name", "label": "Name"}, {"key": "kv", "label": "Highest voltage", "unit": "kV"}, {"key": "operator", "label": "Operator"},
        away, *where], shown[:MAX_ROWS], note=more(shown, MAX_ROWS))
    if len(place_away):
        band = vector.band_index(place_away, BANDS_KM)
        labels = [f"Up to {BANDS_KM[0]} km", *(f"{a} to {b} km" for a, b in zip(BANDS_KM, BANDS_KM[1:])), f"More than {BANDS_KM[-1]} km"]
        ctx.add_table("settlements", "Settlements by distance to the nearest power line", [
            {"key": "band", "label": "Distance"}, {"key": "n", "label": "Settlements"}, {"key": "share", "label": "Share", "unit": "%"}],
            [{"band": lab, "n": int((band == i).sum()), "share": round(100 * float((band == i).mean()), 1)} for i, lab in enumerate(labels)],
            note="Cities, towns, villages and hamlets mapped in OpenStreetMap. Close to a line doesn't mean connected.")
    lines_z = s.zones.measure(near.geoms)
    subs_z, plants_z = s.count_per_unit(near_stations.of("Substation")), s.count_per_unit(near_plants)
    per_zone = []
    for i, gid, name, a in s.zones.rows():
        km = sum(lines_z.get(i, {}).values())
        per_zone.append({"unit": name, "km": round(km, 1), "density": round(km / a, 3) if a else 0, "subs": int(subs_z[i]), "plants": int(plants_z[i]),
                         "near": round(100 * sum(served_z.get(i, {}).values()) / a) if a else 0})
    per_zone.sort(key=lambda r: (-r["km"], r["unit"]))
    ctx.add_table("per_zone", "Per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "km", "label": "Power lines", "unit": "km"}, {"key": "density", "label": "Density", "unit": "km/km²"},
        {"key": "subs", "label": "Substations"}, {"key": "plants", "label": "Power plants"},
        {"key": "near", "label": f"Land within {near_km:g} km of a line", "unit": "%"}], per_zone)
    ctx.progress(85)

    # Maps -----------------------------------------------------------------------------------------------------
    fit = s.fit(near, near_stations, near_plants)
    marks = ["lines"] if len(near) else ()
    s.map_sites("stations", "Substations and transformers", near_stations, STATIONS, radius=4, fit=fit, marks=marks,
                facts=[("kV", kv), ("operator", lambda p: p.get("operator", ""))])
    s.map_sites("plants_map", "Power plants by fuel", near_plants, FUELS, prop="fuel", radius=7, fit=fit, marks=marks,
                facts=[("capacity_MW", lambda p: p["mw"]), ("source", lambda p: p["source"])])
    s.map_lines("lines", "Power lines by voltage", near, LINES, fit=fit,
                facts=[("voltage", lambda p: p.get("voltage", "")), ("operator", lambda p: p.get("operator", ""))])
    vector.write_csv(ctx.path("power.csv"), [{"group": "power plant", **r} for r in plant_rows]
                     + [{"group": r["kind"].lower(), **r} for r in station_rows],
                     ["group", "name", "kind", "mw", "kv", "operator", "away", "unit", "lon", "lat", "source"])
    ctx.add_file("csv", "Power plants, substations and transformers (CSV)", ctx.path("power.csv"))

    # Summary --------------------------------------------------------------------------------------------------
    hit = s.nearest(lines)
    if total_km:
        text = f"{total_km:,.1f} km of power line are mapped inside the area. "
    elif hit:
        text = f"No power line is mapped inside the area; the nearest is {place(hit)}. "
    else:
        text = f"No power line is mapped in the area or within {SEARCH_KM} km. "
    far = [f"{label} {place(h)}" for label, h in (("high-voltage line (60 kV or more)", s.nearest(high)), ("substation", s.nearest(substations)),
                                                  ("power plant", s.nearest(plants))) if h]
    text += f"Nearest: {'; '.join(far)}. " if far else ""
    text += f"{100 * served_km2 / s.area_km2:.0f}% of the land" if s.area_km2 else ""
    text += (f" and {100 * float((place_away <= near_km).mean()):.0f}% of the mapped settlements lie" if len(place_away) else " lies")
    text += f" within {near_km:g} km of a mapped line. "
    if len(near_plants):
        mw = sum(p["mw"] or 0 for p in near_plants.props)
        text += (f"{len(near_plants):,} power plant{'s' if len(near_plants) > 1 else ''} in the area"
                 + (f" and within {s.around_km:g} km" if s.around_km else "") + (f", {mw:,.0f} MW where the capacity is known" if mw >= 1 else "") + ". ")
    snap = ctx.snapshot()
    ctx.summary(text + (f"OpenStreetMap of {snap}. " if snap else "")
                + "High-voltage lines are mapped well, local distribution lines often aren't: confirm with the power utility.")
    if total_km:
        ctx.propose_evidence("1.3", "Power lines mapped in the project area (OpenStreetMap)", round(total_km, 1), "km", "verify",
                             caveats="Length of the lines mapped, not of lines built or upgraded by the project; use it to check the "
                                     "route and verify works against imagery by date.", reference_date=snap or "current")
    ctx.progress(100)
