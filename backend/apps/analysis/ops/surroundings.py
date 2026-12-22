"""
Sites and lines in an area and around it (power, transport hubs, utilities): what lies inside, what lies within a
distance the user chooses, and the nearest of each kind however far it is.

    s = Surroundings(ctx, around_km=50, level=2)
    lines = s.features("lines", kind_of)                 # Found: an OpenStreetMap input
    ports = s.sites(rows, lambda r: "Seaport")           # Found: rows with lon and lat
    s.nearest_table([("Seaport", ports)])
"""
from dataclasses import dataclass

import numpy as np
import shapely

from . import vector

SEARCH_KM = 200          # how far around the area OpenStreetMap is read for the nearest of a kind
UNNAMED = "Without a name"
COMPASS = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")


@dataclass
class Found:
    """Features with their kind and distance from the area (km, 0 inside or touching)."""
    geoms: np.ndarray
    props: list
    kinds: np.ndarray
    away: np.ndarray

    def __len__(self):
        return len(self.geoms)

    def pick(self, mask):
        idx = np.flatnonzero(mask)
        return Found(self.geoms[idx], [self.props[i] for i in idx], self.kinds[idx], self.away[idx])

    def of(self, *kinds):
        return self.pick(np.isin(self.kinds.astype(str), kinds))

    @property
    def inside(self):
        return self.pick(self.away == 0)

    def __add__(self, other):
        return Found(np.concatenate([self.geoms, other.geoms]), self.props + other.props,
                     np.concatenate([self.kinds, other.kinds]), np.concatenate([self.away, other.away]))


class Surroundings:
    def __init__(self, ctx, around_km, level=2):
        self.ctx, self.around_km = ctx, float(around_km or 0)
        self.zones = ctx.vzones(level)
        self.zone_names = dict(zip(self.zones.ids.tolist(), self.zones.names))
        # The area of influence itself: units may leave parts of it out (coast, border).
        self.area = shapely.make_valid(ctx.frame.to_m(shapely.geometry.shape(ctx.area_geojson)))
        shapely.prepare(self.area)
        self.reach = shapely.buffer(self.area, self.around_km * 1000) if self.around_km else self.area
        self.area_km2 = shapely.area(self.area) / 1e6
        self.bbox = ctx.bbox(buffer_m=max(self.around_km, SEARCH_KM) * 1000)

    # Reading ----------------------------------------------------------------------------------
    def found(self, geoms, props, kinds):
        geoms = np.asarray(geoms, dtype=object)
        away = shapely.distance(geoms, self.area) / 1000 if len(geoms) else np.zeros(0)
        return Found(geoms, list(props), np.asarray(kinds, dtype=object), away)

    def features(self, input_name, kind_of, optional=False):
        """An OpenStreetMap input. kind_of(props) -> the kind, None to leave a feature out."""
        layer = (self.ctx.try_features if optional else self.ctx.features)(input_name, self.bbox)
        if layer is None:
            return self.found([], [], [])
        kinds = [kind_of(p) for p in layer.props]
        keep = np.array([i for i, k in enumerate(kinds) if k], dtype=int)
        return self.found(layer.geoms[keep], [layer.props[i] for i in keep.tolist()], [kinds[i] for i in keep.tolist()])

    def sites(self, rows, kind_of):
        """Rows with lon and lat (apps.analysis.data.sites)."""
        if not rows:
            return self.found([], [], [])
        xy = self.ctx.frame.lonlat_to_m([(r["lon"], r["lat"]) for r in rows])
        return self.found(shapely.points(xy), rows, [kind_of(r) for r in rows])

    def once(self, found, metres=300):
        """One of each site mapped several times: of the same kind within `metres`, the ones without a name or with
        the same name as another are left out (a station is often a point, a building and a platform)."""
        order = sorted(range(len(found)), key=lambda i: not found.props[i].get("name"))  # named ones first
        kept = []
        for i in order:
            name = (found.props[i].get("name") or "").casefold()
            if not any(found.kinds[i] == found.kinds[j] and name in ("", (found.props[j].get("name") or "").casefold())
                       and shapely.dwithin(found.geoms[i], found.geoms[j], metres) for j in kept):
                kept.append(i)
        return found.pick(np.isin(np.arange(len(found)), kept))

    # Selecting --------------------------------------------------------------------------------
    def near(self, found):
        """Those inside the area or within the distance looked at around it."""
        return found.pick(found.away <= self.around_km)

    def km_inside(self, found):
        """Length of each line inside the area (km)."""
        return shapely.length(shapely.intersection(found.geoms, self.area)) / 1000 if len(found) else np.zeros(0)

    def direction(self, geom):
        """Compass direction from the middle of the area to the nearest point of a geometry."""
        c = shapely.centroid(self.area)
        x, y = shapely.get_coordinates(shapely.shortest_line(c, geom))[-1]
        dx, dy = x - c.x, y - c.y
        return COMPASS[int(round(np.degrees(np.arctan2(dx, dy)) / 45)) % 8] if dx or dy else ""

    # Results ----------------------------------------------------------------------------------
    def nearest(self, found):
        """(props, km, direction) of the nearest feature; None if there is none."""
        if not len(found):
            return None
        i = int(np.argmin(found.away))
        return found.props[i], float(found.away[i]), self.direction(found.geoms[i]) if found.away[i] > 0 else ""

    def nearest_table(self, groups, title="The nearest of each"):
        """groups: [(label, Found)]; a kind with nothing found says so."""
        rows = []
        for label, found in groups:
            hit = self.nearest(found)
            rows.append({"kind": label, "name": (hit[0].get("name") or UNNAMED) if hit else f"None within {SEARCH_KM} km",
                         "away": round(hit[1], 1) if hit else None, "direction": hit[2] if hit else ""})
        self.ctx.add_table("nearest", title, [
            {"key": "kind", "label": "Type"}, {"key": "name", "label": "Name"},
            {"key": "away", "label": "Distance from the area", "unit": "km"}, {"key": "direction", "label": "Direction"}], rows,
            note="Straight-line distance; 0 = in the area.")
        return rows

    def nearest_metric(self, name, label, found, note=""):
        """A card with the distance to the nearest one ('in the area' when it is inside)."""
        hit = self.nearest(found)
        if hit:
            who, inside = hit[0].get("name") or note, hit[1] < 0.05
            self.ctx.add_metric(name, label, "In the area" if inside else round(hit[1], 1), "" if inside else "km",
                                note=", ".join(x for x in (who, hit[2]) if x))
        return hit

    def rows(self, found, extra=()):
        """Table rows of sites, nearest first. extra: [(key, fn(props))]."""
        lon, lat = vector.lonlat(self.ctx.frame, found.geoms)
        unit = self.zones.assign(found.geoms)
        out = [{"name": p.get("name") or UNNAMED, "kind": found.kinds[i], **{k: fn(p) for k, fn in extra},
                "away": round(float(found.away[i]), 1), "unit": self.zone_names.get(int(unit[i]), ""),
                "lon": round(float(lon[i]), 5), "lat": round(float(lat[i]), 5), "source": p.get("osm_id") or p.get("source", "")}
               for i, p in enumerate(found.props)]
        out.sort(key=lambda r: (r["away"], str(r["kind"]), r["name"] == UNNAMED, r["name"]))
        return out

    def count_per_unit(self, found):
        return self.zones.count(self.zones.assign(found.geoms)) if len(found) else np.zeros(self.zones.size, int)

    def fit(self, *found):
        """Map box around the distance looked at, when something shown lies outside the area."""
        if not self.around_km or not any(len(f) and (f.away > 0).any() for f in found):
            return None
        return [round(float(v), 6) for v in shapely.bounds(self.ctx.frame.to_deg(self.reach))]

    def map_sites(self, name, title, found, colours, prop="type", radius=5, facts=(), fit=None, marks=()):
        """A map of points by kind. colours: {kind: colour} in legend order; facts: [(key, fn(props))] for the pop-up."""
        if not len(found):
            return
        present = set(found.kinds.tolist())
        vector.write_geojson(self.ctx.path(f"{name}.geojson"), self.ctx.frame, vector.anchor(found.geoms), [
            {k: v for k, v in {"name": p.get("name") or "", prop: found.kinds[i], **{k: fn(p) for k, fn in facts},
                               "km_from_area": round(float(found.away[i]), 1), "osm_id": p.get("osm_id", "")}.items() if v not in ("", None)}
            for i, p in enumerate(found.props)])
        self.ctx.add_vector(name, title, f"{name}.geojson", {
            "property": prop, "color": next(iter(colours.values())), "radius": radius, "shape": "point",
            "classes": [{"value": k, "label": k, "color": c} for k, c in colours.items() if k in present]}, fit=fit, marks=marks)

    def map_lines(self, name, title, found, styles, facts=(), fit=None, marks=()):
        """A map of lines by kind, cut to the distance looked at. styles: {kind: (colour, width)}."""
        idx, cut = vector.clip(found.geoms, self.reach)
        if not len(cut):
            return
        kinds = [found.kinds[i] for i in idx.tolist()]
        km = shapely.length(shapely.intersection(cut, self.area)) / 1000
        vector.write_geojson(self.ctx.path(f"{name}.geojson"), self.ctx.frame, cut, [
            {k: v for k, v in {"name": found.props[i].get("name") or "", "type": kinds[j], **{k: fn(found.props[i]) for k, fn in facts},
                               "km_in_area": round(float(km[j]), 2), "osm_id": found.props[i].get("osm_id", "")}.items() if v not in ("", None)}
            for j, i in enumerate(idx.tolist())])
        self.ctx.add_vector(name, title, f"{name}.geojson", {
            "property": "type", "color": next(iter(styles.values()))[0], "width": 1.6, "shape": "line",
            "classes": [{"value": k, "label": k, "color": c, "width": w} for k, (c, w) in styles.items() if k in kinds]},
            fit=fit, marks=marks)


def more(rows, limit):
    """A table note when only the first rows are shown."""
    return f"The first {limit} of {len(rows):,}; all are in the CSV." if len(rows) > limit else ""


def place(hit):
    """'12.3 km to the north-east (Name)' or 'in the area (Name)' for a nearest() result."""
    who = f" ({hit[0]['name']})" if hit[0].get("name") else ""
    return (f"{hit[1]:,.1f} km to the {hit[2]}" if hit[1] >= 0.05 else "in the area") + who
