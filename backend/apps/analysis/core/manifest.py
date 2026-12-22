"""
The analysis manifest schema (analyses/<category>/<id>/manifest.yaml).

A manifest says what an analysis is, which phases it serves, what it needs and what it
produces. It is validated here when analyses are loaded and by `manage.py check_analyses`;
errors name the file and the field. The validated manifest is still used as a plain dict
by the rest of the platform (registry, API, runner).
"""
import json
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

PHASES = ("preparation", "implementation", "completion")
INPUT_TYPES = ("raster", "vector_point", "vector_line", "vector_polygon", "table")
OUTPUT_TYPES = ("metric", "table", "image", "vector", "file", "raster", "chart")
ENGINES = ("gdal", "grass", "whitebox")
QUEUES = ("light", "raster", "heavy")
ID_RE = r"^[a-z][a-z0-9_]{1,58}$"
SEMVER_RE = r"^\d+\.\d+\.\d+$"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Input(_Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    type: Literal[INPUT_TYPES]
    label: str
    default: str | None = None          # dataset id (apps.analysis.data registry)
    source: Literal["project_area"] | None = None
    # Map style of the input layer when shown (vector inputs)
    color: str | None = None
    radius: float | None = None
    width: float | None = None


class Inputs(_Strict):
    required: list[Input] = []
    optional: list[Input] = []


def parse_point(v):
    """[lon, lat] (6 decimals) from a list or a "lon, lat" string; None if it isn't a valid point."""
    if isinstance(v, str):
        v = [x for x in v.replace(";", ",").replace(" ", ",").split(",") if x]
    try:
        lon, lat = (float(x) for x in v)
    except (TypeError, ValueError):
        return None
    return [round(lon, 6), round(lat, 6)] if -180 <= lon <= 180 and -90 <= lat <= 90 else None


LINE_MAX_POINTS = 500


def parse_line(v):
    """[[lon, lat], …] (2 to LINE_MAX_POINTS points, repeats dropped) from a list or its JSON text; None if it isn't a line."""
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return None
    if not isinstance(v, (list, tuple)) or len(v) > LINE_MAX_POINTS:
        return None
    out = []
    for p in v:
        q = parse_point(p) if isinstance(p, (list, tuple)) else None
        if q is None:
            return None
        if not out or q != out[-1]:
            out.append(q)
    return out if len(out) >= 2 else None


def parse_polygon(v):
    """GeoJSON MultiPolygon of an area drawn on the map, from a dict or its JSON text; (None, problem) if it isn't one."""
    from apps.projects.geometry import GeometryError, drawn_area
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            v = None
    try:
        mp, _ = drawn_area(v)
    except GeometryError as exc:
        return None, str(exc)
    return json.loads(mp.geojson), None


def when_ok(when, values):
    """Whether a `when` rule ({param: [allowed values]}) holds for the given parameter values (compared as text)."""
    if not when:
        return True
    return all(str(values.get(k)) in {str(v) for v in allowed} for k, allowed in when.items())


class Choice(_Strict):
    value: str | int | float
    label: str
    # Offered only while other parameters have these values, e.g. {variable: [PCP, RET]} (the run form hides it).
    when: dict[str, list[str | int | float]] | None = None


class CriteriaLayer(_Strict):
    """A layer a `criteria` parameter can use: a range of values (slope, elevation…) or classes (land cover)."""
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    label: str
    kind: Literal["range", "classes"]
    unit: str = ""
    classes: list[Choice] = []
    group: str = ""


def parse_criteria(value, layers):
    """
    Check a list of criteria against the layers a parameter offers. Each row:
        {"layer": id, "min": number|None, "max": number|None, "classes": [values], "weight": 0–100, "must": bool}
    A range row needs min or max; a classes row needs at least one class. Returns (rows, None) or (None, message).
    A JSON string is accepted too (the run form sends one).
    """
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return None, "The conditions couldn't be read."
    if not isinstance(value, list) or not value:
        return None, "Add at least one condition."
    if len(value) > 40:
        return None, "Use at most 40 conditions."
    by_id = {(l["id"] if isinstance(l, dict) else l.id): (l if isinstance(l, dict) else l.model_dump()) for l in layers}
    rows = []
    for n, r in enumerate(value, start=1):
        if not isinstance(r, dict) or r.get("layer") not in by_id:
            return None, f"Condition {n}: choose a layer."
        lay = by_id[r["layer"]]
        try:
            weight = float(r.get("weight") or 0)
        except (TypeError, ValueError):
            return None, f"Condition {n} ({lay['label']}): the weight must be a number."
        if not 0 <= weight <= 100:
            return None, f"Condition {n} ({lay['label']}): the weight must be between 0 and 100."
        row = {"layer": lay["id"], "weight": weight, "must": bool(r.get("must"))}
        if lay["kind"] == "range":
            lo, hi = r.get("min"), r.get("max")
            try:
                lo = None if lo in (None, "") else float(lo)
                hi = None if hi in (None, "") else float(hi)
            except (TypeError, ValueError):
                return None, f"Condition {n} ({lay['label']}): the limits must be numbers."
            if lo is None and hi is None:
                return None, f"Condition {n} ({lay['label']}): give a minimum, a maximum or both."
            if lo is not None and hi is not None and lo > hi:
                return None, f"Condition {n} ({lay['label']}): the minimum is above the maximum."
            row.update(min=lo, max=hi)
        else:
            allowed = {str(c["value"]) for c in lay.get("classes", [])}
            chosen = [c for c in (r.get("classes") or []) if str(c) in allowed]
            if not chosen:
                return None, f"Condition {n} ({lay['label']}): choose at least one class."
            row["classes"] = chosen
        rows.append(row)
    if not any(r["weight"] > 0 for r in rows) and not all(r["must"] for r in rows):
        return None, "Give at least one condition a weight, or mark them all as must-haves."
    return rows, None


PeriodSource = Literal["wapor", "jrc_water", "cci_lc", "modis", "modis_aqua", "sentinel2", "lulc", "worldcover", "hansen", "worldpop", "ghsl"]


class Parameter(_Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    # point: [lon, lat] picked on the map in the run form (e.g. a catchment outlet); default null = required
    # line: [[lon, lat], …] drawn on the map in the run form
    # polygon: an area drawn on the map in the run form (polygons, rectangles, circles), a GeoJSON MultiPolygon
    # criteria: a list of conditions with weights (site suitability), on the layers listed in `layers`
    # layer: one of the project's vector layers (area of influence, analysis and Toolbox results), by id
    # period: a month or year of a data source (data/periods.py); default "first", "latest" or a period
    type: Literal["number", "choice", "text", "boolean", "point", "line", "polygon", "criteria", "layer", "period"]
    label: str
    # Shown and checked only while other parameters have these values, e.g. {aoi: [point]}.
    when: dict[str, list[str | int | float]] | None = None
    # layer: the geometry it must have
    geometry: Literal["polygon", "line", "point"] | None = None
    # period: where its limits come from; years instead of months always (yearly) or while other parameters have
    # these values, e.g. {step: [A]}
    source: PeriodSource | None = None
    # period: another source while other parameters have these values, e.g. {ghsl: {population_dataset: [ghsl_pop]}}
    source_when: dict[PeriodSource, dict[str, list[str | int | float]]] | None = None
    # period: may be left out ("none"), e.g. a year to compare with
    optional: bool = False
    yearly: bool = False
    yearly_when: dict[str, list[str | int | float]] | None = None
    # period: the running year is offered too (e.g. for seasons, which may be over already)
    running_when: dict[str, list[str | int | float]] | None = None
    default: Any = None
    min: float | None = None
    max: float | None = None
    choices: list[Choice] = []
    layers: list[CriteriaLayer] = []

    @model_validator(mode="after")
    def _consistent(self):
        if self.type == "criteria":
            if not self.layers:
                raise ValueError("a criteria parameter needs layers")
            if self.default is not None:
                _, problem = parse_criteria(self.default, self.layers)
                if problem:
                    raise ValueError(f"default criteria: {problem}")
        if self.type == "period":
            if not self.source:
                raise ValueError("a period parameter needs a source")
            if not re.fullmatch(r"first|latest|\d{4}(-\d{2})?" + ("|none" if self.optional else ""), str(self.default)):
                raise ValueError('a period parameter\'s default is "first", "latest", a year or a month (YYYY-MM)')
        if self.type == "choice":
            if not self.choices:
                raise ValueError("a choice parameter needs choices")
            if self.default is not None and str(self.default) not in {str(c.value) for c in self.choices}:
                raise ValueError(f"default {self.default!r} isn't one of the choices")
        if self.type == "point" and self.default is not None:
            ok = isinstance(self.default, (list, tuple)) and len(self.default) == 2 and all(isinstance(v, (int, float)) for v in self.default)
            if not ok or not (-180 <= self.default[0] <= 180 and -90 <= self.default[1] <= 90):
                raise ValueError("a point parameter's default is [lon, lat] or null")
        if self.type == "number" and self.default is not None:
            if not isinstance(self.default, (int, float)):
                raise ValueError("a number parameter needs a number default")
            if self.min is not None and self.default < self.min or self.max is not None and self.default > self.max:
                raise ValueError(f"default {self.default} is outside {self.min}–{self.max}")
        return self


class Output(_Strict):
    type: Literal[OUTPUT_TYPES]
    # A name, or a family of names ending in "*" (e.g. layer_* for one map layer per input)
    name: str = Field(pattern=r"^[a-z][a-z0-9_]*\*?$")
    optional: bool = False              # may be missing (e.g. depends on optional data)
    legend: str | None = None           # legend file in the analysis folder (raster outputs)


class Cri(_Strict):
    code: str
    role: Literal["measure", "estimate", "verify", "context", "recorded"]


class Limits(_Strict):
    max_area_km2: float | None = Field(default=None, gt=0)


class DataSource(_Strict):
    """Data run.py reads itself, not through an input (WaPOR, JRC, Sentinel-2)."""
    title: str = Field(min_length=3)    # "Precipitation (FAO WaPOR v3 L1, from CHIRPS)"
    resolution: str = ""
    citation: str = ""


class Manifest(_Strict):
    id: str = Field(pattern=ID_RE)
    version: str = Field(pattern=SEMVER_RE)
    title: str = Field(min_length=3)
    question: str = ""
    description: str = ""
    status: Literal["curated", "experimental", "deprecated"] = "curated"
    hidden: bool = False                # not listed and can't be started; earlier results still open
    category: str
    themes: list[str] = []
    phases: list[Literal[PHASES]] = Field(min_length=1)
    cri: list[Cri] = []
    inputs: Inputs = Inputs()
    data: list[DataSource] = []
    parameters: list[Parameter] = []
    outputs: list[Output] = []
    requires: list[Literal[ENGINES]] = []
    limits: Limits = Limits()
    queue: Literal[QUEUES] = "light"
    runtime: str = ""                   # e.g. "under 1 minute for 10,000 km²"
    citations: list[str] = []
    steps: list[Any] = []               # outline of the method (documentation)
    acceptance: Any = None              # acceptance checks (documentation)

    @field_validator("version", mode="before")
    @classmethod
    def _version_str(cls, v):
        return str(v) if isinstance(v, (int, float)) else v

    @model_validator(mode="after")
    def _unique_names(self):
        for what, items in (("phases", self.phases), ("parameter names", [p.name for p in self.parameters]),
                            ("output names", [o.name for o in self.outputs]),
                            ("input names", [i.name for i in self.inputs.required + self.inputs.optional])):
            dupes = sorted({x for x in items if items.count(x) > 1})
            if dupes:
                raise ValueError(f"{what} must be unique (repeated: {', '.join(dupes)})")
        return self


def _layer_title(layer_id):
    """A project layer's name: "Streams by Strahler order (Stream network and order, run #3)" for run-3-streams."""
    m = re.fullmatch(r"run-(\d+)-(.+)", layer_id)
    if not m:
        return layer_id
    from ..models import ModuleRun
    run = ModuleRun.objects.filter(pk=int(m[1])).select_related("module").first()
    title = next((o.get("title") for o in (run.outputs or []) if o.get("name") == m[2]), None) if run else None
    return f"{title} ({run.module.title}, run #{run.pk})" if title else layer_id


def settings_text(manifest, params):
    """A run's settings as [(label, value)] in the form's order: its labels, choices by their label ("District", not 2)."""
    specs = {p["name"]: p for p in manifest.get("parameters") or [] if p.get("name")}
    rows = []
    order = {name: i for i, name in enumerate(specs)}
    for k, v in sorted((params or {}).items(), key=lambda kv: order.get(kv[0], len(order))):
        spec = specs.get(k, {})
        if spec.get("type") == "point" and parse_point(v):
            lon, lat = parse_point(v)
            v = f"{abs(lat):g}° {'N' if lat >= 0 else 'S'}, {abs(lon):g}° {'E' if lon >= 0 else 'W'}"
        if spec.get("type") == "layer" and v:
            v = _layer_title(str(v))
        if spec.get("type") == "line" and isinstance(v, list):
            v = f"{len(v)} points drawn on the map"
        if spec.get("type") == "polygon" and isinstance(v, dict):
            from django.contrib.gis.geos import GEOSGeometry
            from apps.projects.geometry import area_km2
            km2 = area_km2(GEOSGeometry(json.dumps(v), srid=4326))
            v = f"{km2:,.1f} km² drawn on the map" if km2 >= 1 else f"{km2 * 100:,.1f} ha drawn on the map"
        if spec.get("type") == "period" and spec.get("optional") and str(v) in ("none", "0", "0.0", ""):
            v = "None"
        choice = next((c for c in spec.get("choices") or [] if str(c["value"]) == str(v)), None)
        rows.append((spec.get("label") or k.replace("_", " ").capitalize(), choice["label"] if choice else v))
    return rows


def _where(loc):
    return ".".join(str(p) for p in loc) or "(top level)"


def validate_manifest(data, path=""):
    """Validate a manifest dict; returns it unchanged, or raises ValueError naming the file and fields."""
    if not isinstance(data, dict):
        raise ValueError(f"{path}: the manifest must be a YAML mapping")
    try:
        Manifest.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(f"{_where(e['loc'])}: {re.sub(r'^Value error, ', '', e['msg'])}" for e in exc.errors())
        raise ValueError(f"{path}: {problems}") from None
    return data
