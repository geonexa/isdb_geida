"""
A year compared with the normal of several years, from MODIS (data/modis.py): the same dates of the year are compared
with each other, so clouds on some dates don't make a year look better or worse than it was.

    c = compare(ctx, "ndvi", 2026, (2001, 2020), months=(4, 6))
    c.places[0].value, .normal, .anomaly      # the area of influence, then its administrative units
    c.value_map, c.anomaly_map, c.condition_map
"""
import calendar
import datetime as dt
import json
from dataclasses import dataclass, field

import numpy as np

from ..core.errors import AnalysisError
from ..data import modis
from ..data.base import DatasetUnavailable
from . import grid as G
from . import water

SEASONS = {"year": (1, 12), "jan_mar": (1, 3), "apr_jun": (4, 6), "jul_sep": (7, 9), "oct_dec": (10, 12), "jan_jun": (1, 6), "jul_dec": (7, 12)}
MIN_YEARS = 5               # of normal years, and of values a pixel's normal needs
MIN_SEEN = 0.3              # a date counts for a place when this share of it was seen


@dataclass
class Place:
    name: str
    km2: float
    dates: np.ndarray = None                # mean of each date of the chosen year (NaN: not seen)
    normal_dates: np.ndarray = None
    low_dates: np.ndarray = None
    high_dates: np.ndarray = None
    value: float = None                     # over the season
    normal: float = None
    anomaly: float = None
    years: dict = field(default_factory=dict)      # {year: anomaly}


@dataclass
class Comparison:
    year: int
    base: list
    span: str                               # "April to June 2026"
    days: list                              # first day of the year of each date
    season: list                            # whether each date is in the season
    places: list
    grid: G.Grid
    value_map: np.ndarray
    anomaly_map: np.ndarray
    condition_map: np.ndarray               # 0-100 between the lowest and highest of the normal years

    @property
    def rank(self):
        """(position from the lowest, number of years) of the chosen year among itself and the normal years."""
        y = self.places[0].years
        return 1 + sum(v < y[self.year] for k, v in y.items() if k != self.year), len(y)


def weigh(geojson, grid):
    """(rows, cols, km² inside) of a lon/lat polygon on an equal-area grid; border pixels count for the part inside."""
    import shapely
    from rasterio.warp import transform_geom
    from shapely.geometry import mapping, shape
    dense = shapely.segmentize(shape(geojson), 0.02)       # straight borders bend on the sinusoidal grid
    geom = transform_geom("EPSG:4326", grid.crs, json.loads(json.dumps(mapping(dense))))
    w, s, e, n = shape(geom).bounds
    t, (rows, cols) = grid.transform, grid.shape
    c0, c1 = max(0, int((w - t.c) // t.a)), min(cols, int((e - t.c) // t.a) + 1)
    r0, r1 = max(0, int((n - t.f) // t.e)), min(rows, int((s - t.f) // t.e) + 1)
    if c1 <= c0 or r1 <= r0:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    sub = G.Grid(grid.crs, t * t.translation(c0, r0), (r1 - r0, c1 - c0))
    size = sub.shape[0] * sub.shape[1]
    cov = sub.coverage(geom, factor=max(1, min(50 if size <= 2500 else 10, int((3e7 / size) ** 0.5))))
    r, c = np.nonzero(cov)
    return r + r0, c + c0, cov[r, c] * grid.pixel_area_m2 / 1e6


def _means(stack, w):
    """Mean of a place on each date, NaN where too little of it was seen."""
    r, c, km2 = w
    v = stack[:, r, c]
    ok = np.isfinite(v)
    seen = (ok * km2).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(seen >= MIN_SEEN * max(km2.sum(), 1e-9), np.where(ok, v, 0).dot(km2) / seen, np.nan)


def _mean(a, axis=0):
    """nanmean without warnings; NaN where nothing is there."""
    ok = np.isfinite(a)
    n = ok.sum(axis=axis)
    return np.where(n > 0, np.where(ok, a, 0).sum(axis=axis) / np.maximum(n, 1), np.nan)


def compare(ctx, band, year, base, months=(1, 12), lo=5, hi=75):
    base = [y for y in range(min(base), max(base) + 1) if y != year]
    if len(base) < MIN_YEARS:
        raise AnalysisError(f"Choose at least {MIN_YEARS} normal years to compare with, besides {year}.")
    days, step = modis.slots(band), modis.BANDS[band].step
    middle = [dt.date(2001, 1, 1) + dt.timedelta(days=min(364, d - 1 + step // 2)) for d in days]
    season = np.array([months[0] <= m.month <= months[1] for m in middle])
    bbox = ctx.bbox()
    grid = modis.grid(band, bbox)
    where = water.places(ctx, int(ctx.params.get("zone_level") or 2))
    weights = [weigh(g, grid) for _, g in where]
    places = [Place(name, float(w[2].sum())) for (name, _), w in zip(where, weights)]

    # The normal of each date and pixel is added up year by year, so many years never sit in memory together.
    shape = (int(season.sum()), *grid.shape)
    total, count = np.zeros(shape, "float32"), np.zeros(shape, "uint8")
    low, high = np.full(shape, np.inf, "float32"), np.full(shape, -np.inf, "float32")
    series = {}
    years = [year] + base                   # the chosen year first: without it there is nothing to compare
    try:
        for k, y in enumerate(years):
            stack = modis.read_year(band, y, bbox)
            series[y] = np.stack([_means(stack, w) for w in weights])
            part = stack[season]
            if y == year:
                now = part
                if not np.isfinite(series[y][0][season]).any():
                    raise AnalysisError(f"MODIS has no usable values for the area in this period of {year}: it isn't published yet, or clouds hid the ground. "
                                        "Choose another year or a longer period.")
            else:
                ok = np.isfinite(part)
                total[ok] += part[ok]
                count += ok
                np.fmin(low, part, out=low)
                np.fmax(high, part, out=high)
            ctx.progress(lo + (hi - lo) * (k + 1) / len(years))
    except DatasetUnavailable as exc:
        raise AnalysisError(str(exc)) from None

    enough = count >= min(MIN_YEARS, len(base))
    with np.errstate(invalid="ignore", divide="ignore"):
        normal = np.where(enough, total / np.maximum(count, 1), np.nan)
        diff = _mean(now - normal)
        value = _mean(np.where(np.isfinite(diff), normal, np.nan)) + diff
        spread = np.where(enough & (high - low > 0.02), high - low, np.nan)
        condition = np.clip(_mean((now - low) / spread) * 100, 0, 100)

    for p, place in enumerate(places):
        past = np.stack([series[y][p] for y in base])
        there = np.isfinite(past).sum(axis=0) >= min(MIN_YEARS, len(base))
        place.dates = series[year][p]
        place.normal_dates = np.where(there, _mean(past), np.nan)
        place.low_dates = np.where(there, np.min(np.where(np.isfinite(past), past, np.inf), axis=0), np.nan)
        place.high_dates = np.where(there, np.max(np.where(np.isfinite(past), past, -np.inf), axis=0), np.nan)
        both = season & np.isfinite(place.dates) & np.isfinite(place.normal_dates)
        if both.any():
            place.value, place.normal = float(place.dates[both].mean()), float(place.normal_dates[both].mean())
            place.anomaly = place.value - place.normal
        for y in years:
            d = (series[y][p] - place.normal_dates)[both if both.any() else season]      # the same part of the season in every year
            if np.isfinite(d).any():
                place.years[y] = float(d[np.isfinite(d)].mean())
    if places[0].anomaly is None:
        raise AnalysisError("Clouds hid the ground too often to compare this period with the normal years. Choose a longer period or more normal years.")

    # A running season ends with its last date.
    last = max(i for i in np.flatnonzero(season) if np.isfinite(places[0].dates[i]))
    first_m, last_m = months[0], max(months[0], middle[last].month) if year == dt.date.today().year else months[1]
    span = str(year) if (first_m, last_m) == (1, 12) else f"{calendar.month_name[first_m]} {year}" if first_m == last_m else f"{calendar.month_name[first_m]} to {calendar.month_name[last_m]} {year}"
    return Comparison(year, base, span, days, season.tolist(), places, grid, value, diff, condition)


def date_label(day):
    d = dt.date(2001, 1, 1) + dt.timedelta(days=day - 1)
    return f"{d.day} {calendar.month_abbr[d.month]}"


def by_month(days, step, *series):
    """[(month 1-12, mean of each series)] of dated values; a month uses the dates all the series have."""
    month = np.array([(dt.date(2001, 1, 1) + dt.timedelta(days=min(364, d - 1 + step // 2))).month for d in days])
    ok = np.all([np.isfinite(s) for s in series], axis=0)
    return [(m, *(float(s[ok & (month == m)].mean()) if (ok & (month == m)).any() else None for s in series)) for m in range(1, 13)]


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def yearly(place, digits):
    """(chart points of each year's difference from normal, note): years that weren't compared stay as gaps on the axis."""
    known = sorted(place.years)
    points = [[str(y), round(place.years[y], digits) if y in place.years else None] for y in range(known[0], known[-1] + 1)]
    return points, "Years without a bar are not among the normal years." if len(points) > len(known) else ""
