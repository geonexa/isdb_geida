"""Railways, airports and seaports in and around the area, and the nearest of each (OSM, OurAirports, World Bank)."""
import numpy as np
import shapely

from apps.analysis.data import sites
from apps.analysis.data.base import DatasetUnavailable
from apps.analysis.ops import inventory, vector
from apps.analysis.ops.surroundings import SEARCH_KM, Surroundings, more, place

RAIL = {"Railway in use": ("#212529", 2.6), "Metro or tram": ("#C2255C", 2.2), "Siding or yard": ("#868E96", 1.4),
        "Planned or under construction": ("#E8890C", 2.0), "Not in use": ("#C4A484", 1.8)}
IN_USE = ("Railway in use", "Metro or tram")
STATION, HARBOUR, SEAPORT = "Railway station", "Harbour", "International seaport"
LARGE, MEDIUM, SMALL = "Large airport", "Medium airport", "Small airport or airstrip"
HUBS = {STATION: "#C2255C", LARGE: "#5F3DC4", MEDIUM: "#7048E8", SMALL: "#B197FC", SEAPORT: "#0B4F8A", HARBOUR: "#4DABF7"}
MAX_ROWS = 60


def rail_kind(p):
    r = p.get("railway")
    if r in ("disused", "abandoned"):
        return "Not in use"
    if r in ("construction", "proposed"):
        return "Planned or under construction"
    if p.get("service"):
        return "Siding or yard"
    return "Railway in use" if r in ("rail", "narrow_gauge") else "Metro or tram"


def _listed(ctx, s, name, kind_of, missing):
    try:
        rows = getattr(sites, name)(log=ctx.log)
    except DatasetUnavailable as exc:
        ctx.log(str(exc))
        missing.append(sites.LISTS[name]["title"])
        return s.found([], [], [])
    ctx.record_dataset(f"sites:{name}", sites.describe(name))
    return s.sites([{**r, "source": sites.LISTS[name]["citation"].split(",")[0]} for r in rows], kind_of)


def run(ctx):
    around = ctx.params.get("around_km")
    which = ctx.params.get("airports") or "all"
    s = Surroundings(ctx, 100 if around is None else around, int(ctx.params.get("zone_level") or 2))
    rail = s.features("railways", rail_kind) + s.features("rail_unused", rail_kind, optional=True)
    stations = s.once(s.features("stations", lambda p: STATION))
    harbours = s.once(s.features("harbours", lambda p: HARBOUR, optional=True), 1000)
    ctx.progress(45)
    missing = []
    airports = _listed(ctx, s, "airports", lambda r: r["kind"], missing)
    seaports = _listed(ctx, s, "seaports", lambda r: SEAPORT, missing)
    scheduled = airports.pick(np.array([p["scheduled"] for p in airports.props], dtype=bool))
    if which != "all":
        airports = scheduled if which == "scheduled" else airports.of(LARGE, MEDIUM)
    # A harbour of OpenStreetMap at a listed seaport is that seaport.
    if len(harbours) and len(seaports):
        harbours = harbours.pick(vector.nearest(harbours.geoms, seaports.geoms)[1] > 5000)
    ctx.progress(60)

    near_rail, hubs = s.near(rail), s.near(stations + airports + seaports + harbours)
    km_in = s.km_inside(near_rail)
    km_near = shapely.length(shapely.intersection(near_rail.geoms, s.reach)) / 1000 if len(near_rail) else np.zeros(0)
    used = np.isin(near_rail.kinds.astype(str), IN_USE)
    rail_km = float(km_in[used].sum())
    lines = rail.of(*IN_USE)
    ctx.log(f"In the area and within {s.around_km:g} km: {float(km_near[used].sum()):,.0f} km of railway in use, {len(hubs):,} stations, airports and ports")

    # Cards ----------------------------------------------------------------------------------------------------
    ctx.add_metric("rail_km", "Railway in the area", round(rail_km, 1), "km", note="in use, without sidings and yards")
    if not rail_km:
        s.nearest_metric("nearest_railway", "Nearest railway in use", lines)
    s.nearest_metric("nearest_station", "Nearest railway station", stations)
    s.nearest_metric("nearest_airport", "Nearest airport with scheduled flights", scheduled)
    s.nearest_metric("nearest_seaport", "Nearest international seaport", seaports)

    # Tables ---------------------------------------------------------------------------------------------------
    groups = [("Railway in use", lines), (STATION, stations)]
    if len(airports) or len(scheduled):
        groups += [("Airport with scheduled flights", scheduled)] + ([] if which == "scheduled" else [
            ("Airport or airstrip, any size" if which == "all" else "Large or medium airport", airports)])
    groups += ([(SEAPORT, seaports)] if len(seaports) else []) + ([(HARBOUR, harbours)] if len(harbours) else [])
    s.nearest_table(groups)
    if len(near_rail):
        ctx.add_table("rail", "Railways", [
            {"key": "kind", "label": "Type"}, {"key": "km_in", "label": "In the area", "unit": "km"}, {"key": "km", "label": "In and around", "unit": "km"}],
            [{"kind": k, "km_in": round(float(km_in[near_rail.kinds == k].sum()), 1), "km": round(float(km_near[near_rail.kinds == k].sum()), 1)}
             for k in RAIL if (near_rail.kinds == k).any()], note="Length of track as mapped: a double track counts twice.")
    flights = lambda p: ("Yes" if p["scheduled"] else "No") if "scheduled" in p else ""  # noqa: E731
    rows = s.rows(hubs, extra=[("flights", flights), ("code", lambda p: p.get("iata") or ""), ("country", lambda p: p.get("country", ""))])
    ctx.add_table("hubs_list", "Stations, airports and ports", [
        {"key": "name", "label": "Name"}, {"key": "kind", "label": "Type"}, {"key": "flights", "label": "Scheduled flights"},
        {"key": "code", "label": "Code"}, {"key": "away", "label": "Distance from the area", "unit": "km"}, {"key": "unit", "label": "Unit"},
        {"key": "lon", "label": "Longitude"}, {"key": "lat", "label": "Latitude"}], rows[:MAX_ROWS], note=more(rows, MAX_ROWS))
    rail_z = s.zones.measure(near_rail.geoms[used])
    inside = hubs.inside
    count = {k: s.count_per_unit(f) for k, f in (("stations", inside.of(STATION)), ("airports", inside.of(LARGE, MEDIUM, SMALL)),
                                                 ("ports", inside.of(SEAPORT, HARBOUR)))}
    per_zone = [{"unit": name, "km": round(sum(rail_z.get(i, {}).values()), 1), **{k: int(c[i]) for k, c in count.items()}}
                for i, gid, name, a in s.zones.rows()]
    per_zone.sort(key=lambda r: (-r["km"], -r["stations"], -r["airports"], r["unit"]))
    ctx.add_table("per_zone", "Per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "km", "label": "Railway in use", "unit": "km"}, {"key": "stations", "label": "Stations"},
        {"key": "airports", "label": "Airports"}, {"key": "ports", "label": "Ports and harbours"}], per_zone, note=inventory.OSM_CAVEAT)
    ctx.progress(80)

    # Maps -----------------------------------------------------------------------------------------------------
    fit = s.fit(near_rail, hubs)
    s.map_sites("hubs", "Stations, airports and ports", hubs, HUBS, radius=6, fit=fit, marks=["railways_map"] if len(near_rail) else (),
                facts=[("scheduled_flights", flights), ("code", lambda p: p.get("iata") or ""), ("source", lambda p: p.get("source", "OpenStreetMap"))])
    s.map_lines("railways_map", "Railways", near_rail, RAIL, fit=fit,
                facts=[("usage", lambda p: p.get("usage", "")), ("gauge", lambda p: p.get("gauge", "")), ("operator", lambda p: p.get("operator", ""))])
    vector.write_csv(ctx.path("transport_hubs.csv"), rows, ["name", "kind", "flights", "code", "country", "away", "unit", "lon", "lat", "source"])
    ctx.add_file("csv", "Stations, airports and ports (CSV)", ctx.path("transport_hubs.csv"))

    # Summary --------------------------------------------------------------------------------------------------
    hit = s.nearest(lines)
    if rail_km:
        text = f"{rail_km:,.1f} km of railway in use are mapped inside the area. "
    elif hit:
        text = f"No railway in use is mapped inside the area; the nearest is {place(hit)}. "
    else:
        text = f"No railway in use is mapped in the area or within {SEARCH_KM} km. "
    far = [f"{label} {place(h)}" for label, h in (("station", s.nearest(stations)), ("airport with scheduled flights", s.nearest(scheduled)),
                                                  ("international seaport", s.nearest(seaports))) if h]
    text += f"Nearest: {'; '.join(far)}. " if far else ""
    unused = float(km_in[near_rail.kinds == "Not in use"].sum()) if len(near_rail) else 0.0
    text += f"{unused:,.1f} km of railway in the area are mapped as not in use. " if unused >= 0.05 else ""
    text += f"Not available: {', '.join(missing)}. " if missing else ""
    snap = ctx.snapshot()
    ctx.summary(text + (f"OpenStreetMap of {snap}. " if snap else "")
                + "Distances are straight lines; whether trains or flights run today should be confirmed with the operators.")
    if rail_km:
        ctx.propose_evidence("2.3", "Railway in use mapped in the project area (OpenStreetMap)", round(rail_km, 1), "km", "verify",
                             caveats="Length of the existing track mapped, not of track built or upgraded by the project; use it to check "
                                     "the alignment and verify works against imagery by date.", reference_date=snap or "current")
    ctx.progress(100)
