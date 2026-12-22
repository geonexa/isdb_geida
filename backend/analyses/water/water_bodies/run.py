"""Rivers and water bodies in and around the area: OpenStreetMap, plus water seen by satellite (JRC) that it doesn't map."""
import numpy as np
import shapely
from shapely import STRtree

from apps.analysis.data import surface_water as J
from apps.analysis.data.base import DatasetUnavailable
from apps.analysis.ops import vector

# waterway tag -> (label, colour, line width)
LINES = {"river": ("River", "#08519C", 2.6), "canal": ("Canal", "#7B3FA0", 2.0), "stream": ("Stream", "#4292C6", 1.2),
         "drain": ("Drain or ditch", "#8FA3AD", 1.0), "ditch": ("Drain or ditch", "#8FA3AD", 1.0)}
SATELLITE = "Seen by satellite only"
BODIES = {"Lake": "#2171B5", "Reservoir or basin": "#0B7285", "Pond": "#4FB3BF", "River surface": "#6BAED6",
          "Other or not stated": "#9ECAE1", SATELLITE: "#E8890C"}
BODY_OF = {"lake": "Lake", "oxbow": "Lake", "lagoon": "Lake", "reservoir": "Reservoir or basin", "basin": "Reservoir or basin",
           "pond": "Pond", "river": "River surface", "stream": "River surface", "canal": "River surface"}
MAX_ROWS = 40
MIN_SEEN_HA = 0.5           # smaller satellite patches (under six pixels) are mostly noise


def ha(v):
    """A size in words: hectares, km² from 1,000 ha."""
    return f"{v / 100:,.0f} km²" if v >= 1000 else f"{v:,.1f} ha"


def body_kind(p):
    if p.get("water") in BODY_OF:
        return BODY_OF[p["water"]]
    return "Reservoir or basin" if p.get("landuse") in ("reservoir", "basin") else "Other or not stated"


def seen_by_satellite(ctx, bbox, share, mapped, min_m2):
    """Polygons (metres) of water JRC saw at least `share` % of the time and OpenStreetMap doesn't map."""
    from rasterio.features import shapes
    mask = J.read("occurrence", bbox) >= share
    if not mask.any():
        return []
    ctx.record_dataset("jrc:occurrence", {
        "id": "jrc_gsw_occurrence", "title": "JRC Global Surface Water v1.4, occurrence", "resolution": "30 m",
        "citation": "Pekel et al. 2016, JRC Global Surface Water v1.4", "reference_date": "1984 to 2021",
        "licence": "free with attribution"})
    polys = np.array([shapely.geometry.shape(g) for g, _ in shapes(mask.astype("uint8"), mask=mask, connectivity=8,
                                                                  transform=J.grid(bbox).transform)], dtype=object)
    polys = shapely.make_valid(ctx.frame.to_m(polys))
    polys = polys[shapely.area(polys) >= min_m2]
    if not len(polys) or not len(mapped):
        return list(polys)
    tree, out = STRtree(mapped), []
    for g in polys:
        near = tree.query(g, predicate="intersects")
        rest = shapely.difference(g, shapely.union_all(mapped[near])) if len(near) else g
        # The rim of a mapped lake is left over too: keep only water that is mostly unmapped.
        if rest.area >= max(min_m2, 0.5 * g.area):
            out.append(rest)
    return out


def run(ctx):
    p = ctx.params
    around = float(p.get("around_km") if p.get("around_km") is not None else 5) * 1000
    min_m2 = float(p.get("min_ha") if p.get("min_ha") is not None else 0) * 1e4
    share = int(p.get("satellite") if p.get("satellite") is not None else 50)
    bbox = ctx.bbox(buffer_m=max(around, 100))
    ways, osm = ctx.features("waterways", bbox), ctx.features("bodies", bbox)
    ctx.progress(35)
    zones = ctx.vzones(int(p.get("zone_level") or 2))
    # The area of influence itself: units may leave parts of it out (coast, border).
    area = shapely.make_valid(ctx.frame.to_m(shapely.geometry.shape(ctx.area_geojson)))
    reach = shapely.buffer(area, around) if around else area
    area_km2 = shapely.area(area) / 1e6

    # Rivers and streams ---------------------------------------------------------------------------------------
    main = p.get("lines") == "main"
    keep = [i for i, q in enumerate(ways.props) if q.get("waterway") in (("river", "canal") if main else LINES)]
    ways = ways.subset(np.array(keep, dtype=int))
    idx, cut = vector.clip(ways.geoms, reach)
    way_props = [ways.props[i] for i in idx.tolist()]
    way_kind = [LINES[q["waterway"]][0] for q in way_props]
    way_in = shapely.length(shapely.intersection(cut, area)) / 1000 if len(cut) else np.zeros(0)
    way_km = shapely.length(cut) / 1000 if len(cut) else np.zeros(0)
    way_away = shapely.distance(cut, area) / 1000 if len(cut) else np.zeros(0)

    # Water bodies ---------------------------------------------------------------------------------------------
    poly = np.isin(shapely.get_type_id(osm.geoms), (3, 6)) if len(osm) else np.zeros(0, bool)
    osm = osm.subset(poly)
    geoms, props = list(osm.geoms), [{"name": q.get("name") or "", "kind": body_kind(q), "osm_id": q.get("osm_id", "")} for q in osm.props]
    if share:
        try:
            extra = seen_by_satellite(ctx, bbox, share, osm.geoms, max(min_m2, MIN_SEEN_HA * 1e4))
            geoms += extra
            props += [{"name": "", "kind": SATELLITE, "osm_id": ""} for _ in extra]
        except DatasetUnavailable as exc:
            ctx.log(f"{exc} Only water mapped in OpenStreetMap is listed.")
            share = 0
    ctx.progress(65)
    geoms = np.array(geoms, dtype=object)
    big = shapely.area(geoms) >= min_m2 if len(geoms) else np.zeros(0, bool)
    geoms, props = geoms[big], [q for q, b in zip(props, big) if b]
    bidx, bcut = vector.clip(geoms, reach)
    bodies = [props[i] for i in bidx.tolist()]
    b_full = shapely.area(geoms[bidx]) / 1e4 if len(bidx) else np.zeros(0)
    b_in = shapely.area(shapely.intersection(bcut, area)) / 1e6 if len(bcut) else np.zeros(0)
    b_away = shapely.distance(bcut, area) / 1000 if len(bcut) else np.zeros(0)
    ctx.log(f"In and around the area: {len(cut):,} river and stream segments, {len(bcut):,} water bodies "
            f"({sum(q['kind'] == SATELLITE for q in bodies):,} seen by satellite only)")

    # Lists ----------------------------------------------------------------------------------------------------
    rivers = {}
    for i, q in enumerate(way_props):
        # Named ones by name; the unnamed of a kind together, those inside the area apart from those around it.
        inside = way_in[i] > 0
        key = (q.get("name") or "", way_kind[i], bool(inside) if not q.get("name") else None)
        r = rivers.setdefault(key, {"name": q.get("name") or "Without a name", "kind": way_kind[i], "km_in": 0.0, "km": 0.0, "away": np.inf})
        r["km_in"] += float(way_in[i])
        r["km"] += float(way_km[i])
        r["away"] = min(r["away"], float(way_away[i]))
    river_rows = [{**r, "km_in": round(r["km_in"], 1), "km": round(r["km"], 1), "away": round(r["away"], 1)} for r in rivers.values()]
    river_rows.sort(key=lambda r: (r["name"] == "Without a name", r["away"] > 0, -r["km_in"], r["away"], -r["km"]))

    lon, lat = vector.lonlat(ctx.frame, bcut)
    body_rows = [{"name": q["name"] or "Without a name", "kind": q["kind"], "ha": round(float(b_full[i]), 1),
                  "ha_in": round(float(b_in[i]) * 100, 1), "away": round(float(b_away[i]), 1), "lon": round(float(lon[i]), 5),
                  "lat": round(float(lat[i]), 5), "osm_id": q["osm_id"]} for i, q in enumerate(bodies)]
    body_rows.sort(key=lambda r: (r["away"] > 0, -r["ha_in"], r["away"], -r["ha"]))

    # Totals: overlapping shapes (a reservoir mapped twice) count once ----------------------------------------------
    n_in = int((b_in > 0).sum())
    whole = shapely.union_all(bcut) if len(bcut) else None
    water_km2 = float(shapely.intersection(whole, area).area) / 1e6 if whole is not None else 0.0
    line_km = float(way_in.sum())
    kinds = np.array(way_kind, dtype=object)
    river_km = float(way_in[kinds == "River"].sum()) if len(kinds) else 0.0
    by_kind = []
    for k in dict.fromkeys(v[0] for v in LINES.values()):
        sel = kinds == k
        if len(kinds) and float(way_in[sel].sum()) >= 0.05:
            by_kind.append({"kind": k, "n": None, "km": round(float(way_in[sel].sum()), 1), "ha": None})
    bk = np.array([q["kind"] for q in bodies], dtype=object)
    for k in BODIES:
        sel = (bk == k) & (b_in > 0) if len(bk) else np.zeros(0, bool)
        if sel.any():
            by_kind.append({"kind": k, "n": int(sel.sum()), "km": None, "ha": round(float(b_in[sel].sum()) * 100, 1)})

    lines_z = zones.measure(cut)
    water_z = zones.measure(np.array([whole], dtype=object)) if whole is not None else {}
    count_z = np.zeros(zones.size, int)
    if len(bcut):
        _, hit = zones.tree.query(bcut, predicate="intersects")
        count_z = np.bincount(zones.ids[hit], minlength=zones.size)
    per_zone = []
    for i, gid, name, a in zones.rows():
        km, w = sum(lines_z.get(i, {}).values()), sum(water_z.get(i, {}).values())
        per_zone.append({"unit": name, "km": round(km, 1), "density": round(km / a, 3) if a else 0, "n": int(count_z[i]),
                         "ha": round(w * 100, 1), "share": round(100 * w / a, 2) if a else 0})
    per_zone.sort(key=lambda r: (-r["ha"], -r["km"], r["unit"]))
    ctx.progress(80)

    # Results --------------------------------------------------------------------------------------------------
    what = "Rivers and canals" if main else "Rivers, streams and canals"
    ctx.add_metric("line_km", what, round(line_km, 1), "km", note="mapped inside the area")
    ctx.add_metric("river_km", "Rivers", round(river_km, 1), "km", note="without streams and canals")
    ctx.add_metric("bodies", "Water bodies", n_in, "", note="in the area" + (f", {min_m2 / 1e4:g} ha or larger" if min_m2 else ""))
    ctx.add_metric("water_km2", "Open water", round(water_km2, 3 if water_km2 < 1 else 1), "km²",
                   note=f"{100 * water_km2 / area_km2:.2g}% of the area" if area_km2 else "")
    near = None
    if not n_in and len(b_away):
        near = min(body_rows, key=lambda r: r["away"])
        ctx.add_metric("nearest", "Nearest water body", near["away"], "km", note=f"{near['name']}, {near['kind'].lower()}")

    more = lambda rows: f"The first {MAX_ROWS} of {len(rows):,}; all are in the CSV." if len(rows) > MAX_ROWS else ""  # noqa: E731
    away = {"key": "away", "label": "Distance from the area", "unit": "km"}
    ctx.add_table("rivers_list", what, [
        {"key": "name", "label": "Name"}, {"key": "kind", "label": "Type"}, {"key": "km_in", "label": "In the area", "unit": "km"},
        {"key": "km", "label": "In and around", "unit": "km"}, away], river_rows[:MAX_ROWS], note=more(river_rows))
    ctx.add_table("bodies_list", "Water bodies", [
        {"key": "name", "label": "Name"}, {"key": "kind", "label": "Type"}, {"key": "ha", "label": "Size", "unit": "ha"},
        {"key": "ha_in", "label": "In the area", "unit": "ha"}, away, {"key": "lon", "label": "Longitude"},
        {"key": "lat", "label": "Latitude"}], body_rows[:MAX_ROWS], note=more(body_rows))
    ctx.add_table("by_kind", "By type, inside the area", [
        {"key": "kind", "label": "Type"}, {"key": "n", "label": "Number"}, {"key": "km", "label": "Length", "unit": "km"},
        {"key": "ha", "label": "Size", "unit": "ha"}], by_kind)
    ctx.add_table("per_zone", "Per administrative unit", [
        {"key": "unit", "label": "Unit"}, {"key": "km", "label": what, "unit": "km"}, {"key": "density", "label": "Density", "unit": "km/km²"},
        {"key": "n", "label": "Water bodies"}, {"key": "ha", "label": "Open water", "unit": "ha"},
        {"key": "share", "label": "Share of the unit", "unit": "%"}], per_zone)

    # Maps: cut to the distance looked at; zoomed out when something lies outside the area ---------------------------------
    outside = bool((way_away > 0).any() or (b_away > 0).any() or (way_km - way_in > 0.05).any())
    fit = [round(float(v), 6) for v in shapely.bounds(ctx.frame.to_deg(reach))] if around and outside else None
    if len(bcut):
        order = np.argsort(-shapely.area(bcut))
        vector.write_geojson(ctx.path("water.geojson"), ctx.frame, bcut[order], [
            {k: v for k, v in {"name": bodies[i]["name"], "type": bodies[i]["kind"], "size_ha": round(float(b_full[i]), 1),
                               "km_from_area": round(float(b_away[i]), 1), "osm_id": bodies[i]["osm_id"]}.items() if v != ""}
            for i in order.tolist()])
        present = set(bk.tolist())
        ctx.add_vector("water", "Water bodies", "water.geojson", {
            "property": "type", "color": BODIES["Lake"], "opacity": 0.75,
            "classes": [{"value": k, "color": c, "label": k} for k, c in BODIES.items() if k in present]},
            fit=fit, marks=["rivers"] if len(cut) else ())
    if len(cut):
        vector.write_geojson(ctx.path("rivers.geojson"), ctx.frame, cut, [
            {k: v for k, v in {"name": q.get("name") or "", "type": way_kind[i], "intermittent": q.get("intermittent") or "",
                               "km_in_area": round(float(way_in[i]), 2), "osm_id": q.get("osm_id", "")}.items() if v != ""}
            for i, q in enumerate(way_props)])
        styles = {v[0]: v for v in LINES.values() if v[0] in way_kind}
        ctx.add_vector("rivers", what, "rivers.geojson", {
            "property": "type", "color": "#08519C", "width": 1.4,
            "classes": [{"value": k, "color": c, "label": k, "width": wd} for k, c, wd in styles.values()]}, fit=fit)
    vector.write_csv(ctx.path("rivers_water_bodies.csv"),
                     [{"group": "river", **r} for r in river_rows] + [{"group": "water body", **r} for r in body_rows],
                     ["group", "name", "kind", "km_in", "km", "ha_in", "ha", "away", "lon", "lat", "osm_id"])
    ctx.add_file("csv", "All rivers and water bodies (CSV)", ctx.path("rivers_water_bodies.csv"))

    # Summary --------------------------------------------------------------------------------------------------
    names = [r["name"] for r in river_rows if r["name"] != "Without a name" and r["km_in"] > 0 and r["kind"] == "River"][:3]
    text = (f"{line_km:,.1f} km of {what.lower()} are mapped inside the area" + (f", among them {', '.join(names)}" if names else "") + ". "
            if line_km else f"No {what.lower().replace(' and ', ' or ')} are mapped inside the area. ")
    size = f" of {min_m2 / 1e4:g} ha or more" if min_m2 else ""
    if n_in:
        top = body_rows[0]
        text += (f"{n_in:,} water bod{'y covers' if n_in == 1 else 'ies cover'} {f'{water_km2:,.0f} km²' if water_km2 >= 10 else ha(water_km2 * 100)} of it; the largest is "
                 f"{top['name'] if top['name'] != 'Without a name' else 'an unnamed one'} ({ha(top['ha_in'])} in the area). ")
    elif near:
        text += f"No water body{size} lies inside it; the nearest is {near['away']:g} km away. "
    else:
        text += f"No water body{size} was found in it" + (f" or within {around / 1000:g} km. " if around else ". ")
    unmapped = int(((bk == SATELLITE) & (b_in > 0)).sum()) if len(bk) else 0
    if unmapped:
        text += f"{unmapped:,} of the water bodies {'is' if unmapped == 1 else 'are'} seen by satellite but not mapped in OpenStreetMap. "
    snap = ctx.snapshot()
    ctx.summary(text + (f"OpenStreetMap of {snap}. " if snap else "")
                + "OpenStreetMap is less complete in rural areas: Stream network and order finds where small streams run from the terrain.")
    ctx.progress(100)
