"""Public facilities in the area: offices, police, post, community, markets, banks and worship by type and admin unit (OSM)."""
from apps.analysis.ops import inventory

ADMIN, SAFETY, COMMUNITY, MARKET, MONEY, WORSHIP = (
    "Government offices", "Police, fire and courts", "Post, community and social", "Markets", "Banks and money transfer",
    "Places of worship")
GROUPS = {ADMIN: "#1971C2", SAFETY: "#B42318", COMMUNITY: "#7048E8", MARKET: "#E8890C", MONEY: "#0CA678", WORSHIP: "#868E96"}
# amenity value -> (type, group)
TYPES = {
    "townhall": ("Town hall", ADMIN), "police": ("Police", SAFETY), "fire_station": ("Fire station", SAFETY),
    "courthouse": ("Court", SAFETY), "prison": ("Prison", SAFETY), "post_office": ("Post office", COMMUNITY),
    "community_centre": ("Community centre", COMMUNITY), "social_facility": ("Social facility", COMMUNITY),
    "library": ("Library", COMMUNITY), "marketplace": ("Market", MARKET), "bank": ("Bank", MONEY),
    "atm": ("Cash machine", MONEY), "bureau_de_change": ("Currency exchange", MONEY),
    "money_transfer": ("Money transfer", MONEY), "place_of_worship": ("Place of worship", WORSHIP)}
OFFICE = "Government office"
GROUP_OF = {**dict(TYPES.values()), OFFICE: ADMIN}
# What each choice reads and keeps
CHOICES = {"all": (["public_services", "markets", "finance", "worship"], set(GROUPS)),
           "admin": ("public_services", {ADMIN, SAFETY}), "community": ("public_services", {COMMUNITY}),
           "markets": ("markets", {MARKET}), "finance": ("finance", {MONEY}), "worship": ("worship", {WORSHIP})}
WORDS = {"all": "public facilities", "admin": "government offices, police stations and courts",
         "community": "post, community and social facilities", "markets": "markets", "finance": "banks and money transfer points",
         "worship": "places of worship"}


def kind(p):
    return TYPES[p["amenity"]][0] if p.get("amenity") in TYPES else OFFICE


def run(ctx):
    choice = ctx.params.get("facilities") or "all"
    names, keep = CHOICES[choice]
    noun = WORDS[choice]
    res = inventory.facilities(
        ctx, names, noun=noun, title=noun[0].upper() + noun[1:], kind_of=kind, groups=GROUPS, group_of=GROUP_OF.get,
        keep=lambda p: GROUP_OF[kind(p)] in keep,
        extra=[("group", "Group", lambda p: GROUP_OF[kind(p)]), ("operator", "Operator", lambda p: p.get("operator", "")),
               ("religion", "Religion", lambda p: (p.get("religion") or "").capitalize())][:3 if choice in ("all", "worship") else 2])
    most = "; ".join(f"{k.lower()}: {n:,}" for k, n in res.kinds[:4])
    ctx.summary(inventory.headline(res, noun, ctx.area_km2, ctx.snapshot())
                + (f"Most common are {most}. " if len(res.kinds) > 1 else "")
                + "OpenStreetMap coverage varies, and small offices and markets are often missing; confirm with local lists.")
    ctx.progress(100)
