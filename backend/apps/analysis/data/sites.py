"""
Open worldwide lists of single sites, as points with a few facts: airports (OurAirports), international seaports
(World Bank) and power plants (WRI Global Power Plant Database). They reach across borders, where a country's
OpenStreetMap extract stops, and say what OpenStreetMap often doesn't: scheduled flights, traffic, capacity.

    rows = sites.airports(log=ctx.log)     # [{"lon", "lat", "name", "country", …}]

Each list is one file of up to 13 MB, kept in DATA_DIR/sites/ and read again when it is older than MAX_AGE; if that
fails, the copy at hand is used.
"""
import csv
import io
import json
import time
import urllib.request
from pathlib import Path

from django.conf import settings

from .base import DatasetUnavailable, cache_lock, part_path

MAX_AGE = 90 * 24 * 3600
LISTS = {
    "airports": {"url": "https://davidmegginson.github.io/ourairports-data/airports.csv", "file": "airports.csv",
                 "title": "Airports (OurAirports)", "citation": "OurAirports", "licence": "public domain"},
    "seaports": {"url": "https://datacatalogfiles.worldbank.org/ddh-published/0038118/DR0046414/attributed_ports.geojson",
                 "file": "seaports.geojson", "title": "International ports (World Bank)",
                 "citation": "World Bank, Global International Ports", "licence": "CC BY 4.0"},
    "power_plants": {"url": "https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv",
                     "file": "power_plants.csv", "title": "Global Power Plant Database v1.3 (WRI)",
                     "citation": "Global Energy Observatory, Google, KTH, Enipedia, WRI, Global Power Plant Database v1.3",
                     "licence": "CC BY 4.0"},
}
AIRPORTS = {"large_airport": "Large airport", "medium_airport": "Medium airport", "small_airport": "Small airport or airstrip"}


def _file(name, log):
    spec = LISTS[name]
    out = Path(settings.DATA_DIR) / "sites" / spec["file"]
    fresh = lambda: out.exists() and time.time() - out.stat().st_mtime < MAX_AGE  # noqa: E731
    if fresh():
        return out
    with cache_lock(out):
        if fresh():
            return out
        tmp = part_path(out)
        try:
            req = urllib.request.Request(spec["url"], headers={"User-Agent": "GEIDA"})
            with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310 (fixed public servers)
                tmp.write_bytes(resp.read())
            _parse(name, tmp)  # an error page never replaces a good copy
            tmp.replace(out)
        except (OSError, ValueError, KeyError) as exc:
            tmp.unlink(missing_ok=True)
            if not out.exists():
                raise DatasetUnavailable(f"{spec['title']} couldn't be read ({exc}).") from None
            log(f"{spec['title']}: no newer copy could be read; the one of {read_on(name)} is used.")
    return out


def read_on(name):
    """The day a list was downloaded, as YYYY-MM-DD ('' if it wasn't)."""
    out = Path(settings.DATA_DIR) / "sites" / LISTS[name]["file"]
    return time.strftime("%Y-%m-%d", time.gmtime(out.stat().st_mtime)) if out.exists() else ""


def describe(name):
    """The list as a dataset record for a run."""
    spec = LISTS[name]
    return {"id": name, "title": spec["title"], "resolution": "points", "citation": spec["citation"],
            "licence": spec["licence"], "source": spec["url"], "reference_date": read_on(name)}


def _csv_rows(path):
    return list(csv.DictReader(io.StringIO(Path(path).read_text(encoding="utf-8-sig"))))


def _number(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _parse(name, path):
    rows = {"airports": _airports, "seaports": _seaports, "power_plants": _power_plants}[name](path)
    if not rows:
        raise ValueError("the list is empty")
    return rows


def _airports(path):
    return [{"lon": float(r["longitude_deg"]), "lat": float(r["latitude_deg"]), "name": r["name"], "country": r["iso_country"],
             "kind": AIRPORTS[r["type"]], "scheduled": r["scheduled_service"] == "yes", "iata": r["iata_code"], "id": r["ident"]}
            for r in _csv_rows(path) if r["type"] in AIRPORTS]


def _seaports(path):
    # Latin-1, and followed by a stray line: read the first JSON value only.
    data, _ = json.JSONDecoder(strict=False).raw_decode(Path(path).read_bytes().decode("latin-1"))
    return [{"lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1], "name": f["properties"]["Name"],
             "country": f["properties"]["Country"], "id": f["properties"]["LOCODE"]}
            for f in data["features"] if f.get("geometry")]


def _power_plants(path):
    return [{"lon": float(r["longitude"]), "lat": float(r["latitude"]), "name": r["name"], "country": r["country_long"],
             "fuel": r["primary_fuel"], "mw": _number(r["capacity_mw"]), "id": r["gppd_idnr"]}
            for r in _csv_rows(path) if _number(r["longitude"]) is not None and _number(r["latitude"]) is not None]


def _read(name, log):
    path = _file(name, log)
    try:
        return _parse(name, path)
    except (ValueError, KeyError) as exc:
        raise DatasetUnavailable(f"{LISTS[name]['title']} couldn't be read ({exc}).") from None


def airports(log=print):
    """Airports in use (no heliports or closed ones): kind, scheduled flights (bool), IATA code."""
    return _read("airports", log)


def seaports(log=print):
    """International seaports."""
    return _read("seaports", log)


def power_plants(log=print):
    """Power plants of 1 MW or more known up to 2021: main fuel, capacity (MW)."""
    return _read("power_plants", log)
