"""
The web report as an interactive project dashboard: one large map with every map layer of the report's analyses,
key figures, and per analysis its figures, charts and tables. The PDF keeps the full text (methods, settings,
annex); the dashboard keeps it short. Everything is embedded in one HTML file (Leaflet, data, raster images), so
a stored version works on its own and through share links.

data(report, ctx) gathers what the page needs as JSON; render(ctx, data, ...) writes the page.
"""
import base64
import io
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from django.template.loader import render_to_string

from . import charts, maps, snapshot

STATIC = Path(__file__).resolve().parent / "static" / "reports"
MAX_ROWS = 500              # table rows kept per table (the PDF shows 25)
RASTER_MAX_PX = 1600        # longest side of a raster overlay


# Rasters -----------------------------------------------------------------------------------------------------
def _merc_y(lat):
    lat = max(-85.05, min(85.05, lat))
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def web_raster(png_path, bounds):
    """A run's PNG preview (equal steps of latitude) resampled to equal steps of Web Mercator y, as a data URI,
    so a Leaflet image overlay on its bounds lines up exactly. None if the file is missing."""
    from PIL import Image
    path = Path(png_path)
    if not path.exists() or not bounds:
        return None
    w, s, e, n = bounds
    src = Image.open(path).convert("RGBA")
    scale = min(1.0, RASTER_MAX_PX / max(src.width, src.height))
    ow, oh = max(1, round(src.width * scale)), max(1, round(src.height * scale))
    a = np.asarray(src.resize((ow, src.height), Image.NEAREST))
    y_n, y_s = _merc_y(n), _merc_y(s)
    ys = y_n - (np.arange(oh) + 0.5) * (y_n - y_s) / oh
    lats = np.degrees(2 * np.arctan(np.exp(ys)) - np.pi / 2)
    rows = np.clip(((n - lats) / ((n - s) or 1) * src.height).astype(int), 0, src.height - 1)
    buf = io.BytesIO()
    Image.fromarray(a[rows]).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


# Analyses ----------------------------------------------------------------------------------------------------
def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _table(o, colors):
    cols = o.get("columns") or []
    rows = o.get("rows") or []
    shown = rows[:MAX_ROWS]
    nums = [any(_num(r.get(c["key"])) is not None for r in shown)
            and all(_num(r.get(c["key"])) is not None or r.get(c["key"]) in (None, "") for r in shown) for c in cols]
    # Columns of whole numbers from 1800 to 2200 are years: shown as 2024, not 2,024.
    def as_year(v):
        try:
            f = float(v)
        except (TypeError, ValueError):
            return None
        return int(f) if f.is_integer() and 1800 <= f <= 2200 else None
    years = [all(r.get(c["key"]) in (None, "") or as_year(r.get(c["key"])) is not None for r in shown)
             and any(r.get(c["key"]) not in (None, "") for r in shown) for c in cols]

    def cell(c, y, v):
        return str(as_year(v)) if y and as_year(v) is not None else snapshot._cell(c["key"], v)
    bar = None
    picked = charts.pick(o)
    if picked:
        lk, vk, unit = picked
        items = [{"label": str(r.get(lk)), "value": float(r[vk]), "color": colors.get(str(r.get(lk)))}
                 for r in rows if _num(r.get(vk)) is not None]
        if len(items) >= 2:
            bar = {"unit": unit, "items": items}
    return {
        "title": o.get("title") or o.get("name"), "note": o.get("note") or "",
        "columns": [{"label": c.get("label") or c["key"], "unit": c.get("unit") or "", "num": n} for c, n in zip(cols, nums)],
        # [display text, sort value] per cell
        "rows": [[[cell(c, y, r.get(c["key"])), _num(r.get(c["key"]))] for c, y in zip(cols, years)] for r in shown],
        "more": max(0, len(rows) - MAX_ROWS), "bar": bar,
    }


def _extent(run, o):
    """fit: the box of a layer that reaches beyond the area; marks: ids of the layers shown together with it."""
    out = {"fit": o["fit"]} if o.get("fit") else {}
    return {**out, "marks": [f"{run.pk}-{n}" for n in o["marks"]]} if o.get("marks") else out


def analysis(run, area):
    """Everything a run shows on the dashboard: all its outputs, not only those chosen for the PDF."""
    m = run.module.manifest or {}
    cat = m.get("category") or ""
    colors = snapshot._legend_colors(run)
    a = {
        "id": run.pk, "module": run.module_id, "title": run.module.title, "question": m.get("question") or "",
        "category": snapshot._category_titles().get(cat, cat.capitalize()), "category_id": cat,
        "color": snapshot.CATEGORY_COLORS.get(cat, "#0B3B47"), "date": run.created.strftime("%d %b %Y"),
        "summary": run.summary or "", "metrics": [], "layers": [], "charts": [], "tables": [],
        "datasets": [{"title": d.get("title") or d.get("id"), "resolution": d.get("resolution") or "",
                      "date": str(d.get("reference_date") or "")} for d in run.datasets or []],
    }
    for o in run.outputs or []:
        t = o.get("type")
        if t == "metric":
            a["metrics"].append({"label": o.get("title"), "value": snapshot._fmt_value(o.get("value")),
                                 "unit": o.get("unit") or "", "note": o.get("note") or ""})
        elif t == "raster" and o.get("file"):
            img = web_raster(run.workdir / o["file"], o.get("bounds"))
            if img:
                a["layers"].append({"id": f"{run.pk}-{o['name']}", "title": o.get("title") or o["name"], "kind": "raster",
                                    **_extent(run, o), "image": img, "bounds": o.get("bounds"), "unit": o.get("unit") or "",
                                    "legend": [{"color": i.get("color"), "label": i.get("label")} for i in o.get("legend") or []]})
        elif t == "vector" and o.get("file"):
            path = run.workdir / o["file"]
            fc = maps.web_geojson(path, o.get("style") or {})
            if fc and fc.get("features"):
                st = o.get("style") or {}
                legend = ([{"color": c.get("color"), "label": c.get("label") or str(c.get("value"))} for c in st.get("classes") or []]
                          if st.get("classes") else [{"color": st.get("color") or "#1f77b4", "label": o.get("title") or o["name"]}])
                a["layers"].append({"id": f"{run.pk}-{o['name']}", "title": o.get("title") or o["name"], "kind": "vector",
                                    **_extent(run, o), "data": fc, "style": o.get("style") or {}, "legend": legend})
        elif t == "chart" and o.get("series"):
            a["charts"].append({"title": o.get("title"), "kind": o.get("kind") or "line", "series": o["series"],
                                "x_label": o.get("x_label") or "", "y_label": o.get("y_label") or "",
                                "unit": o.get("unit") or "", "note": o.get("note") or "",
                                "zero": o.get("zero", True), "x_every": o.get("x_every"), "places": o.get("places")})
        elif t == "table":
            a["tables"].append(_table(o, colors))
    return a


def data(report, ctx):
    """The dashboard's JSON: project, report, basemaps and area, and the analyses (in report order)."""
    from apps.analysis.models import ModuleRun
    p = report.project
    area = getattr(p, "area", None)
    ids = [s.get("run") for s in (report.content or {}).get("sections") or []]
    runs = {r.pk: r for r in ModuleRun.objects.filter(project=p, status="done", pk__in=ids).select_related("module")}
    analyses = [analysis(runs[i], area) for i in ids if i in runs]
    cats = {}
    for a in analyses:
        c = cats.setdefault(a["category_id"], {"id": a["category_id"], "title": a["category"], "color": a["color"], "count": 0})
        c["count"] += 1
    web = ctx.get("web_maps") or {}
    return {
        "report": ctx["report"],
        "project": {k: ctx["project"].get(k) for k in ("code", "title", "country", "facts", "components", "area", "indicators")},
        "base": {"basemap": web.get("basemap") or "satellite", "basemaps": web.get("basemaps") or maps.web_basemaps(),
                 "area": web.get("area"), "view": web.get("area_view")},
        "categories": list(cats.values()),
        "analyses": analyses,
        "datasets": ctx.get("datasets") or [],
    }


# Page --------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _assets():
    js = (STATIC / "vendor/leaflet/leaflet.js").read_text(encoding="utf-8").split("//# sourceMappingURL")[0]
    css = (STATIC / "vendor/leaflet/leaflet.css").read_text(encoding="utf-8")
    return css, js + "\n" + (STATIC / "dashboard.js").read_text(encoding="utf-8"), (STATIC / "dashboard.css").read_text(encoding="utf-8")


def _json_script(obj):
    """JSON safe inside <script type="application/json">."""
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def render(ctx, dash, pdf_url="", status="", fonts_css="", logos=None):
    map_css, js, css = _assets()
    logos = logos or {}
    return render_to_string("reports/dashboard.html", {
        "report": ctx["report"], "project": ctx["project"], "pdf_url": pdf_url, "status": status,
        "fonts_css": fonts_css, "css": css, "map_css": map_css, "js": js, "data": _json_script(dash),
        "isdb_logo": logos.get("isdb"), "geida_logo": logos.get("geida"),
    })
