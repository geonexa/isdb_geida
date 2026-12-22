"""Past earthquakes in and around the area (USGS), and the shaking to expect with the people who live there (GEM)."""
import numpy as np

from apps.analysis.core.errors import AnalysisError
from apps.analysis.data import quakes
from apps.analysis.data.base import DatasetUnavailable
from apps.analysis.ops import grid as G
from apps.analysis.ops import people as P
from apps.analysis.ops import vector
from apps.analysis.ops.surroundings import Surroundings, more, place

SIZES = {"Magnitude 7 and more": "#67000D", "Magnitude 6–6.9": "#D7301F", "Magnitude 5–5.9": "#FC8D59", "Magnitude 4–4.9": "#FDCC8A"}
BREAKS = [0.08, 0.24, 0.40]         # g; the classes of the Global Seismic Hazard Assessment Program
CLASSES = [("Low", "#FFFFB2", "under 0.08 g"), ("Moderate", "#FECC5C", "0.08–0.24 g"), ("High", "#FD8D3C", "0.24–0.40 g"), ("Very high", "#BD0026", "over 0.40 g")]
MAX_ROWS = 25


def size_of(r):
    m = r["mag"]
    return list(SIZES)[0 if m >= 7 else 1 if m >= 6 else 2 if m >= 5 else 3]


def run(ctx):
    around, since, least = float(ctx.params.get("around_km") or 0), int(ctx.params.get("since") or 1970), float(ctx.params.get("min_magnitude") or 5)
    year, level = int(ctx.period("year")), int(ctx.params.get("zone_level") or 2)
    problems = []

    # Past earthquakes -------------------------------------------------------------------------------------------
    s = Surroundings(ctx, around, level)
    try:
        rows = quakes.events(ctx.bbox(buffer_m=around * 1000), since, least, log=ctx.log)
        ctx.record_dataset("quakes", {**quakes.CATALOGUE, "reference_date": f"since {since}"})
        past = s.near(s.sites(sorted(rows, key=lambda r: -r["mag"]), size_of))       # largest first
    except DatasetUnavailable as exc:
        problems.append(str(exc))
        past = None
    ctx.progress(30)

    # Expected shaking and people --------------------------------------------------------------------------------
    pga = None
    try:
        hazard = quakes.shaking(ctx.bbox())
        ctx.record_dataset("shaking", quakes.HAZARD)
        pop, src = P.read_population(ctx, year, P.population_source(ctx, [year]))
        inside, people = ctx.area_mask(pop), np.nan_to_num(pop.data, nan=0.0)
        pga = np.where(inside, G.reproject(hazard, pop.grid, "bilinear").data, np.nan)
        if not np.isfinite(pga).any():
            ctx.log("The GEM seismic hazard map has no values here")
            pga = None
    except DatasetUnavailable as exc:
        problems.append(str(exc))
    if past is None and pga is None:
        raise AnalysisError(" ".join(problems) or "No earthquake data covers the area.")
    for text in problems:
        ctx.log(text)
    ctx.progress(65)

    text = []
    if pga is not None:
        ok, px = np.isfinite(pga), pop.grid.pixel_area_m2 / 1e6
        cls, total, area = np.digitize(pga, BREAKS), P.people(people, ok), float(ok.sum()) * px
        mean, top = float(pga[ok].mean()), float(pga[ok].max())
        strong = P.people(people, ok & (cls >= 2))
        main = CLASSES[int(np.digitize(mean, BREAKS))][0]
        ctx.add_metric("hazard", "Earthquake hazard", main, "", note=f"mean {mean:.2f} g, highest {top:.2f} g")
        ctx.add_metric("people_high", "People where it is high or very high", round(strong), src["people"], note=f"{100 * strong / total if total else 0:.0f}% of {total:,.0f}; {src['name']} {src['year']}")
        ctx.add_table("classes", "Expected shaking", [
            {"key": "hazard", "label": "Hazard"}, {"key": "shaking", "label": "Ground acceleration"}, {"key": "km2", "label": "Area", "unit": "km²"},
            {"key": "share", "label": "Of the area", "unit": "%"}, {"key": "people", "label": "People"}],
            [{"hazard": n, "shaking": r, "km2": round(float((ok & (cls == i)).sum()) * px, 1), "share": round(100 * float((ok & (cls == i)).sum()) * px / area, 1),
              "people": round(P.people(people, ok & (cls == i)))} for i, (n, _, r) in enumerate(CLASSES)],
            note="Peak ground acceleration on rock with a 10% chance of being exceeded in 50 years (once in 475 years on average). 1 g is the pull of gravity.")
        zones = [{"unit": name, "mean": round(float(pga[m & ok].mean()), 2), "top": round(float(pga[m & ok].max()), 2),
                  "hazard": CLASSES[int(np.digitize(pga[m & ok].mean(), BREAKS))][0], "people": round(P.people(people, m & ok))}
                 for _, _, name, m in ctx.zone_masks(pop, level) if (m & ok).any()]
        zones.sort(key=lambda r: -r["mean"])
        ctx.add_table("per_zone", "Expected shaking per administrative unit", [
            {"key": "unit", "label": "Unit"}, {"key": "hazard", "label": "Hazard"}, {"key": "mean", "label": "Mean", "unit": "g"},
            {"key": "top", "label": "Highest", "unit": "g"}, {"key": "people", "label": "People"}], zones)
        text.append(f"The earthquake hazard is {main.lower()}: the ground acceleration with a 10% chance of being exceeded in 50 years is {mean:.2f} g on average and up to {top:.2f} g. "
                    + (f"{strong:,.0f} {src['people']} live where it is high or very high." if strong >= 1 else ""))
    ctx.progress(80)

    if past is not None:
        near = f"in the area and within {around:g} km" if around else "in the area"
        ctx.add_metric("count", f"Earthquakes of magnitude {least:g} or more", len(past), "", note=f"{near}, since {since}")
        strong6 = past.pick(np.array([p["mag"] >= 6 for p in past.props], dtype=bool))
        if len(past):
            big, hit = past.props[0], s.nearest(past.pick([True] + [False] * (len(past) - 1)))
            ctx.add_metric("largest", "Largest earthquake", f"{big['mag']:.1f}", "", note=f"{big['date']}, {place((dict(big, name=''), *hit[1:]))}")
            text.append(f"Since {since}, {len(past):,} earthquake{'s' if len(past) != 1 else ''} of magnitude {least:g} or more happened {near}, {len(strong6)} of them of magnitude 6 or more. "
                        f"The largest was {big['mag']:.1f} on {big['date']}, {place((dict(big, name=''), *hit[1:]))}.")
            found = [{"date": p["date"], "mag": round(p["mag"], 1), "depth": round(p["depth"]) if np.isfinite(p["depth"]) else None, "away": round(float(past.away[i]), 1),
                      "name": p["name"], "lon": round(p["lon"], 3), "lat": round(p["lat"], 3), "id": p["id"]} for i, p in enumerate(past.props)]
            ctx.add_table("events", "Largest earthquakes", [
                {"key": "date", "label": "Date"}, {"key": "mag", "label": "Magnitude"}, {"key": "depth", "label": "Depth", "unit": "km"},
                {"key": "away", "label": "Distance from the area", "unit": "km"}, {"key": "name", "label": "Place"}], found[:MAX_ROWS], note=more(found, MAX_ROWS))
            years = [int(p["date"][:4]) for p in past.props]
            ctx.add_chart("per_year", f"Earthquakes of magnitude {least:g} or more, each year", [{"name": "Earthquakes", "points": [[str(y), years.count(y)] for y in range(since, max(max(years), since) + 1)]}],
                          x_label="Year", y_label="Earthquakes", kind="bar")
            shown = past.pick(np.arange(len(past)) < 3000)
            s.map_sites("epicentres", "Past earthquakes", shown, SIZES, prop="size", radius=6, fit=s.fit(shown),
                        facts=[("date", lambda p: p["date"]), ("magnitude", lambda p: round(p["mag"], 1)), ("depth_km", lambda p: round(p["depth"]) if np.isfinite(p["depth"]) else "")])
            vector.write_csv(ctx.path("earthquakes.csv"), found, ["date", "mag", "depth", "away", "name", "lon", "lat", "id"])
            ctx.add_file("csv", "Past earthquakes (CSV)", ctx.path("earthquakes.csv"))
        else:
            text.append(f"No earthquake of magnitude {least:g} or more is recorded {near} since {since}.")
    if pga is not None:
        ctx.add_raster("shaking", "Expected shaking", pop.like(pga), unit="g", legend={"type": "ranges", "breaks": BREAKS, "unit": "g",
                       "items": [{"color": c, "label": f"{n} ({r})"} for n, c, r in CLASSES]}, marks=["epicentres"] if past is not None and len(past) else ())
        text.append("The shaking is for rock: soft soil shakes more. Structures follow the national building code.")
    ctx.summary(" ".join(t.strip() for t in text) + (f" Not available: {' '.join(problems)}" if problems else ""))
    ctx.progress(100)
