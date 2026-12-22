"""Schools in the area: OSM schools inside the area, by education level and admin unit (vector)."""
import re

from apps.analysis.ops import inventory

LEVELS = {"0": "Pre-primary", "1": "Primary", "2": "Secondary", "3": "Secondary",
          "4": "Post-secondary", "5": "Tertiary", "6": "Tertiary", "7": "Tertiary", "8": "Tertiary"}
# Words in a school's name that tell its level (English, French), for schools without one mapped.
IN_NAME = [("Pre-primary", r"nursery|kindergarten|pre[- ]?primary|day ?care|maternelle|pre[- ]?school"),
           ("Primary", r"(?<!pre-)(?<!pre )(?<!pre)primary|primaire|\bp\.?/?s\.?$|elementary|\bjunior school"),
           ("Secondary", r"secondary|secondaire|high school|\bs\.?s\.?s?\.?$|lyc[ée]e|senior school"),
           ("Tertiary", r"universit")]
NOT_KNOWN = "School (level not mapped)"
GROUPS = {"Pre-primary": "#F59F00", "Primary": "#2B8A3E", "Secondary": "#1971C2", "Post-secondary or tertiary": "#7048E8",
          "Several levels": "#0CA678", "Level not mapped": "#868E96"}
AMENITY = {"kindergarten": "Pre-primary", "college": "Post-secondary", "university": "Tertiary"}


def level(p):
    """Education level from isced:level, else from the amenity, else from the name, else NOT_KNOWN."""
    raw = str(p.get("isced:level") or "").replace(",", ";")
    found = []
    for x in raw.split(";"):
        x = x.strip()
        lab = LEVELS.get(x[:1]) if x else None
        if lab and lab not in found:
            found.append(lab)
    if found:
        return " + ".join(found)
    if p.get("amenity") in AMENITY:
        return AMENITY[p["amenity"]]
    name = (p.get("name") or "").lower().strip()
    return " + ".join(lab for lab, words in IN_NAME if re.search(words, name)) or NOT_KNOWN


def group(kind):
    if " + " in kind:
        return "Several levels"
    return {"Post-secondary": "Post-secondary or tertiary", "Tertiary": "Post-secondary or tertiary",
            NOT_KNOWN: "Level not mapped"}.get(kind, kind)


def operator(p):
    return (p.get("operator:type") or "").replace("_", " ").capitalize()


def run(ctx):
    res = inventory.facilities(ctx, "schools", noun="schools", title="Schools", kind_of=level,
                               kind_label="Level", color="#0B3B47", groups=GROUPS, group_of=group,
                               extra=[("operator", "Operator", operator), ("operator_name", "Operator name",
                                                                           lambda p: p.get("operator", ""))])
    snap = ctx.snapshot()
    common = next((k for k in res.kinds if k[0] != NOT_KNOWN), None)
    ctx.summary(inventory.headline(res, "schools and other education facilities", ctx.area_km2, snap)
                + (f"Where the level is known, the most common is {common[0].lower()} ({common[1]:,}). " if common else "")
                + "OpenStreetMap coverage varies; confirm against the project's school list.")
    ctx.propose_evidence("9.3", "Educational institutions mapped in the project area (OpenStreetMap)", res.n,
                         "Number", "verify",
                         caveats="Count of existing mapped facilities, not of those built by the project; "
                                 "confirm project-built schools against imagery by date.",
                         reference_date=snap or "current")
    ctx.progress(100)
