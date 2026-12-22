"""Health facilities in the area: OSM hospitals, clinics and health posts by type and admin unit."""
import re

from apps.analysis.ops import inventory

TYPES = {"hospital": "Hospital", "clinic": "Clinic / health centre", "centre": "Clinic / health centre",
         "health_post": "Health post", "doctor": "Doctor", "doctors": "Doctor", "birthing_center": "Birthing centre"}
COLOURS = {"Hospital": "#B42318", "Clinic / health centre": "#1971C2", "Health post": "#2B8A3E", "Doctor": "#7048E8",
           "Birthing centre": "#E8590C", "Other health facility": "#868E96"}
# Smaller facilities are often tagged as hospitals; their name says what they are (English, French).
HOSPITAL = r"hospital|h[ôo]pital|\bhosp\b"
SMALLER = [("Health post", r"health post|poste de sant[ée]|aid post|\bhc ?(i|1)$|health cent(re|er) (i|1)$"),
           ("Clinic / health centre", r"\bhc\b|\bh/c\b|health cent(re|er)|health unit|clinic|dispensar|dispensaire"
                                      r"|centre de sant[ée]|medical cent(re|er)|drug shop|pharmacy")]


def kind(p):
    for key in ("healthcare", "amenity"):
        if p.get(key) in TYPES:
            found = TYPES[p[key]]
            name = (p.get("name") or "").lower().strip()
            if found == "Hospital" and not re.search(HOSPITAL, name):
                found = next((k for k, words in SMALLER if re.search(words, name)), found)
            return found
    return "Other health facility"


def run(ctx):
    res = inventory.facilities(ctx, "health", noun="health facilities", title="Health facilities", kind_of=kind,
                               color="#B42318", groups=COLOURS,
                               extra=[("level", "Level", lambda p: p.get("healthcare:level", "")),
                                      ("operator", "Operator", lambda p: (p.get("operator:type") or "").capitalize()),
                                      ("beds", "Beds", lambda p: p.get("beds", ""))])
    snap = ctx.snapshot()
    hospitals = dict(res.kinds).get("Hospital", 0)
    ctx.summary(inventory.headline(res, "health facilities", ctx.area_km2, snap)
                + (f"{hospitals:,} {'is a hospital' if hospitals == 1 else 'are hospitals'}. " if res.n else "")
                + "OpenStreetMap coverage varies; confirm against the Ministry of Health facility list.")
    ctx.propose_evidence("8.1", "Health facilities mapped in the project area (OpenStreetMap)", res.n, "Number",
                         "verify",
                         caveats="Count of existing mapped facilities, not of those built or equipped by the project; "
                                 "confirm project facilities against imagery by date.",
                         reference_date=snap or "current")
    ctx.progress(100)
