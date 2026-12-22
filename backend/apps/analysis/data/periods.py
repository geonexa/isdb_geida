"""
Periods users can choose in run forms (`period` parameters): each source says which months or years it offers.

    wapor      months from January 2018 to two months ago (FAO publishes late or revises the newest ones)
    jrc_water  years 1984 to 2021 (JRC Global Surface Water, yearly maps)
    cci_lc     years 1992 to 2020 (ESA CCI land cover, yearly maps)
    modis      years 2001 to now (vegetation, Terra)
    modis_aqua years 2003 to 2024 (surface temperature). Aqua passes later in the day each year since 2022: over deserts
               the daytime values stay within the normal spread to 2024, and are 1 to 1.6 °C too cool in 2025, 3 to 4 °C in 2026
    sentinel2  years 2017 to now
    lulc       years 2017 to 2023 (Esri / Impact Observatory land cover); worldcover: 2020 and 2021 (ESA WorldCover)
    hansen     years 2001 to 2024 (forest loss)
    worldpop   years 2015 to 2030, projected after 2025; ghsl: every 5 years 1975 to 2030, projected after 2020

A parameter can switch source with another one (`source_when`), and be left out (`optional`, stored as "none").
"""
import re
from datetime import date

WAPOR_FIRST = "2018-01"
YEARS = {"jrc_water": ("1984", "2021"), "cci_lc": ("1992", "2020"), "modis": ("2001", None), "modis_aqua": ("2003", "2024"),
         "sentinel2": ("2017", None), "lulc": ("2017", "2023"), "worldcover": ("2020", "2021"), "hansen": ("2001", "2024"),
         "worldpop": ("2015", "2030"), "ghsl": ("1975", "2030")}
EVERY = {"ghsl": 5}                                    # years between maps, where not 1
PROJECTED_AFTER = {"worldpop": 2025, "ghsl": 2020}
NONE = "none"                                          # an optional period left out
WAPOR_BUFFER_MONTHS = 2      # in December, data is offered up to October


def wapor_latest(today=None):
    """The newest month offered, "YYYY-MM"."""
    t = today or date.today()
    n = t.year * 12 + t.month - 1 - WAPOR_BUFFER_MONTHS
    return f"{n // 12}-{n % 12 + 1:02d}"


def wapor_last_year(today=None):
    """The newest year with all of its months offered."""
    y, m = wapor_latest(today).split("-")
    return int(y) if m == "12" else int(y) - 1


def running_year(today=None):
    """The newest year with some months of satellite data: MODIS comes out a few weeks late."""
    from datetime import timedelta
    return str(((today or date.today()) - timedelta(days=60)).year)


def limits(source, yearly=False, running=False):
    """(first, last) of a source, as "YYYY-MM" months or, for yearly choices, "YYYY" years (running: also this year)."""
    if source in YEARS:
        first, last = YEARS[source]
        return first, last or running_year()
    return (WAPOR_FIRST[:4], wapor_latest()[:4] if running else str(wapor_last_year())) if yearly else (WAPOR_FIRST, wapor_latest())


def source_of(spec, values):
    """The source a period parameter takes its years from, with the form's other values."""
    from ..core.manifest import when_ok
    return next((s for s, when in (spec.get("source_when") or {}).items() if when_ok(when, values)), spec.get("source"))


def years(source):
    """The years of a yearly source for a dropdown, newest first: [{"value", "label"}]."""
    first, last = limits(source, True)
    after = PROJECTED_AFTER.get(source, 9999)
    return [{"value": str(y), "label": f"{y} (projection)" if y > after else str(y)}
            for y in range(int(first), int(last) + 1, EVERY.get(source, 1))][::-1]


def is_yearly(spec, values):
    """Whether a period parameter asks for a year (not a month) with the form's other values."""
    from ..core.manifest import when_ok
    if spec.get("yearly") or spec.get("source") in YEARS:
        return True
    return bool(spec.get("yearly_when")) and when_ok(spec["yearly_when"], values)


def public(spec):
    """A period parameter for the run form: its limits now, for months and for years, and its default."""
    lo, hi = limits(spec["source"], bool(spec.get("yearly")))
    ylo, yhi = limits(spec["source"], True)
    default = {"first": lo, "latest": hi}.get(spec.get("default"), spec.get("default") or hi)
    offered = {"years": years(spec["source"])} if spec["source"] in YEARS else {}
    other = [{"when": when, "years": years(s)} for s, when in (spec.get("source_when") or {}).items()]
    return {**spec, **offered, "other_years": other, "yearly": bool(spec.get("yearly")) or spec["source"] in YEARS,
            "first": lo, "last": hi, "first_year": ylo, "last_year": yhi, "running_year": limits(spec["source"], True, True)[1], "default": default}


def clean(value, spec, values):
    """(period, None), or (None, message). Years are "YYYY", months "YYYY-MM"; "none" when an optional one is left out."""
    label = spec.get("label", spec["name"])
    if spec.get("optional") and str(value if value is not None else "").strip().lower() in ("", "0", NONE):
        return NONE, None
    spec = {**spec, "source": source_of(spec, values)}
    yearly = is_yearly(spec, values)
    from ..core.manifest import when_ok
    lo, hi = limits(spec["source"], yearly, bool(spec.get("running_when")) and when_ok(spec["running_when"], values))
    v = str(value if value not in (None, "") else "latest").strip()
    v = {"first": lo, "latest": hi}.get(v, v)
    if not re.fullmatch(r"\d{4}(-(0[1-9]|1[0-2]))?", v):
        return None, f"{label}: choose a {'year' if yearly else 'month'}."
    if yearly:
        # A month left over from another time step stands for its year; the running year isn't complete yet.
        v = min(v[:4], hi) if "-" in v else v
    elif "-" not in v:
        v = max(f"{v}-01", lo) if spec.get("name", "").startswith("start") else min(f"{v}-12", hi)
    if not lo <= v <= hi:
        return None, f"{label} must be between {lo} and {hi}."
    if spec["source"] in EVERY and v not in {y["value"] for y in years(spec["source"])}:
        return None, f"{label}: this data has a map every {EVERY[spec['source']]} years ({lo}, {int(lo) + EVERY[spec['source']]}, … {hi})."
    return v, None
