"""
Shared steps for OSM inventory modules (schools, health, community facilities, utilities):
read a taxonomy layer, keep features inside the area, assign admin units, count by
type, and write the standard outputs (headline, per-unit table, type table, feature
list, map layer, CSV). Modules add their own summary and evidence on top.

    res = inventory.facilities(ctx, "schools", noun="schools", kind_of=school_level, color="#0B3B47")
"""
from dataclasses import dataclass

import numpy as np
from shapely import STRtree

from . import vector

OSM_CAVEAT = ("OpenStreetMap; completeness varies by country. Counts are of mapped features: "
              "check them against the project's own lists and recent imagery.")


@dataclass
class Inventory:
    n: int
    kinds: list        # [(kind, count)] most common first
    per_zone: list     # table rows
    listing: list      # table rows
    zones_without: list
    layer: vector.Layer
    zone_of: np.ndarray


def facilities(ctx, input_name, *, noun, title, kind_of, kind_label="Type", color="#0B3B47",
               extra=(), zone_level=None, radius=4, groups=None, group_of=None, keep=None):
    """Count point features by type and admin unit and add the standard outputs.

    input_name: a manifest input, or a list of them (inputs that can't be read are named in the log).
    groups: {group: colour} in legend order, with group_of(kind) -> group (default: the kind itself): colours the
    map and gives the columns of the table per unit. Without it, one colour and the four most common types.

    keep(props) -> bool: which features to count (default: all).
    kind_of(props) -> str: the type shown in tables ("Primary", "Clinic", ...).
    extra: [(key, label, fn(props))] additional columns for the feature list.
    """
    level = int(zone_level or ctx.params.get("zone_level") or 3)
    layer = _read(ctx, input_name, ctx.bbox(buffer_m=100))
    if keep:
        layer = layer.subset(np.array([bool(keep(p)) for p in layer.props], dtype=bool))
    ctx.progress(40)
    zones = ctx.vzones(level)
    z = zones.assign(layer.geoms)
    inside = layer.subset(z > 0)
    z = z[z > 0]
    kinds = [kind_of(p) or "Other" for p in inside.props]
    first = once(inside, kinds)
    if len(first) < len(inside):
        ctx.log(f"{len(inside) - len(first):,} {noun} are mapped twice (as a point and as a building or ground): counted once")
        inside, z, kinds = inside.subset(first), z[first], [kinds[i] for i in first.tolist()]
    n = len(inside)
    ctx.log(f"{len(layer):,} {noun} in the search box, {n:,} inside the area")
    ctx.progress(60)

    kind_counts = sorted(_count(kinds).items(), key=lambda kv: (-kv[1], kv[0]))
    group_of = group_of or (lambda k: k)
    grouped = [group_of(k) for k in kinds] if groups else kinds
    top = [g for g in groups if g in set(grouped)] if groups else [k for k, _ in kind_counts[:4]]
    names = dict(zip(zones.ids.tolist(), zones.names))

    per_zone = []
    for i, gid, name, area in zones.rows():
        here = [k for k, zz in zip(grouped, z) if zz == i]
        row = {"zone": name, "gid": gid, "area_km2": round(area, 1), "count": len(here),
               "per_100km2": round(len(here) / area * 100, 2) if area else 0}
        for j, k in enumerate(top):
            row[f"k{j}"] = sum(1 for x in here if x == k)
        per_zone.append(row)
    per_zone.sort(key=lambda r: (-r["count"], r["zone"]))

    lon, lat = vector.lonlat(ctx.frame, inside.geoms)
    listing = []
    for idx, p in enumerate(inside.props):
        row = {"name": p.get("name") or "(unnamed)", "kind": kinds[idx]}
        for key, _, fn in extra:
            row[key] = fn(p)
        row.update({"zone": names[int(z[idx])], "lon": round(float(lon[idx]), 5), "lat": round(float(lat[idx]), 5),
                    "osm_id": p.get("osm_id", "")})
        listing.append(row)
    listing.sort(key=lambda r: (r["zone"], r["kind"], r["name"]))
    named = sum(1 for r in listing if r["name"] != "(unnamed)")
    zones_without = [r["zone"] for r in per_zone if r["count"] == 0]
    ctx.progress(80)

    # Outputs ---------------------------------------------------------------------------
    area = ctx.area_km2 or 0
    ctx.add_metric("count", f"{title} mapped in the area", n, "")
    ctx.add_metric("density", f"{title} per 100 km²", round(n / area * 100, 2) if area else 0, "")
    if n:
        ctx.add_metric("named", "With a name", round(named / n * 100), "%")
    ctx.add_metric("zones_without", f"Units with no {noun}", len(zones_without), "")
    ctx.add_table("by_kind", f"{title} by {kind_label.lower()}", [
        {"key": "kind", "label": kind_label}, {"key": "count", "label": "Mapped"}, {"key": "share", "label": "Share", "unit": "%"}],
        [{"kind": k, "count": c, "share": round(c / n * 100, 1)} for k, c in kind_counts])
    ctx.add_table("per_zone", f"{title} by administrative unit", [
        {"key": "zone", "label": "Unit"}, {"key": "area_km2", "label": "Area", "unit": "km²"},
        {"key": "count", "label": title}, {"key": "per_100km2", "label": "Per 100 km²"},
        *[{"key": f"k{j}", "label": k} for j, k in enumerate(top)]], per_zone)
    ctx.add_table("list", f"{title} list", [
        {"key": "name", "label": "Name"}, {"key": "kind", "label": kind_label},
        *[{"key": key, "label": label} for key, label, _ in extra],
        {"key": "zone", "label": "Unit"}, {"key": "lon", "label": "Lon"}, {"key": "lat", "label": "Lat"},
        {"key": "osm_id", "label": "OSM"}], listing, note=OSM_CAVEAT)

    fname = input_name if isinstance(input_name, str) else "facilities"
    by_group = any(g != k for g, k in zip(grouped, kinds))
    vector.write_geojson(ctx.path(f"{fname}.geojson"), ctx.frame, inside.geoms,
                         [vector.osm_props(p, kind=k, **({"group": g} if by_group else {}), zone=names[int(zz)])
                          for k, g, zz, p in zip(kinds, grouped, z, inside.props)])
    style = {"color": color, "radius": radius, "shape": "point"}
    if groups and n:
        style.update(property="group" if by_group else "kind",
                     classes=[{"value": g, "label": g, "color": groups[g]} for g in top])
    ctx.add_vector("points", title, f"{fname}.geojson", style)
    vector.write_csv(ctx.path(f"{fname}.csv"), listing)
    ctx.add_file("csv", f"{title} list (CSV)", ctx.path(f"{fname}.csv"))
    ctx.progress(90)
    return Inventory(n, kind_counts, per_zone, listing, zones_without, inside, z)


def _read(ctx, names, bbox):
    """One input, or several joined; only fails when none can be read."""
    if isinstance(names, str):
        return ctx.features(names, bbox)
    layers = [lay for lay in (ctx.try_features(x, bbox) for x in names[1:]) if lay is not None]
    first = ctx.try_features(names[0], bbox) if layers else ctx.features(names[0], bbox)
    layers = ([first] if first is not None else []) + layers
    return vector.Layer(np.concatenate([lay.geoms for lay in layers]), [p for lay in layers for p in lay.props])


SAME_PLACE_M = 250


def once(layer, kinds):
    """Indexes of the features to count: of those with the same name and type within SAME_PLACE_M, the first.

    A school is often mapped twice, as a point and as its grounds.
    """
    names = [" ".join((p.get("name") or "").casefold().split()) for p in layer.props]
    keep = np.ones(len(layer), bool)
    if len(layer) > 1:
        tree = STRtree(layer.geoms)
        a, b = tree.query(layer.geoms, predicate="dwithin", distance=SAME_PLACE_M)
        for i, j in sorted(zip(a.tolist(), b.tolist())):
            if i < j and keep[i] and names[i] and names[i] == names[j] and kinds[i] == kinds[j]:
                keep[j] = False
    return np.flatnonzero(keep)


def headline(res, noun, area_km2, snapshot=""):
    """A standard first sentence for inventory summaries."""
    density = res.n / area_km2 * 100 if area_km2 else 0
    where = f"in OpenStreetMap inside the {area_km2:,.0f} km² area"
    if res.n > 1:
        text = f"{res.n:,} {noun} are mapped {where} ({density:.1f} per 100 km²). "
    else:
        text = f"Only one of the {noun} is mapped {where}: {res.listing[0]['name']}. " if res.n else f"No {noun} are mapped {where}. "
    if res.n > 1:
        top = res.per_zone[0]
        if len(res.per_zone) > 1 and top["count"] > res.per_zone[1]["count"]:
            text += f"Most are in {top['zone']} ({top['count']:,}). "
    if res.n and res.zones_without:
        shown = ", ".join(res.zones_without[:5]) + ("…" if len(res.zones_without) > 5 else "")
        one = len(res.zones_without) == 1
        text += f"{len(res.zones_without)} unit{' has' if one else 's have'} none mapped: {shown}. "
    if snapshot:
        text += f"OSM snapshot {snapshot}. "
    return text


def _count(items):
    out = {}
    for x in items:
        out[x] = out.get(x, 0) + 1
    return out

