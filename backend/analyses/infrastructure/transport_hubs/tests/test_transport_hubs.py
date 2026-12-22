import json

from django.conf import settings

from apps.analysis.core.testing import AnalysisTestCase

# Area of the test project: 34.0 to 34.5 E, 2.0 to 2.5 N (0.1 degree is about 11.1 km).


def pt(lon, lat, **p):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": p}


def line(coords, **p):
    return {"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords}, "properties": p}


class Osm(AnalysisTestCase):
    def osm(self, layer, *features):
        """Serve features as an OpenStreetMap layer."""
        for i, f in enumerate(features):
            f["properties"].setdefault("osm_id", f"node/{i + 1}")
        path = self._tmp / f"{layer}.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": list(features)}))
        self.use_dataset(f"osm_{layer}", path)

    def sites(self, file, text):
        """Serve a worldwide list (apps.analysis.data.sites) from a file."""
        folder = settings.DATA_DIR / "sites"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file).write_text(text, encoding="latin-1")


AIRPORTS = """id,ident,type,name,latitude_deg,longitude_deg,iso_country,scheduled_service,iata_code
1,AAAA,small_airport,Inside strip,2.25,34.25,UG,no,
2,BBBB,large_airport,Far International,2.25,35.5,KE,yes,FAR
3,CCCC,closed,Old field,2.3,34.3,UG,no,
4,DDDD,heliport,Pad,2.3,34.3,UG,no,
"""
PORTS = """{"type": "FeatureCollection", "features": [
{"type": "Feature", "properties": {"Country": "Kenya", "LOCODE": "KEMBA", "Name": "Mombasa"}, "geometry": {"type": "Point", "coordinates": [39.66, -4.05]}}]}
System.IO.MemoryStream"""


class TransportHubsTests(Osm):
    analysis_id = "transport_hubs"

    def setUp(self):
        self.sites("airports.csv", AIRPORTS)
        self.sites("seaports.geojson", PORTS)
        self.osm("railways", line([[34.4, 2.2], [34.6, 2.2]], railway="rail"), line([[34.4, 2.21], [34.45, 2.21]], railway="rail", service="siding"))
        self.osm("rail_unused", line([[34.1, 2.1], [34.1, 2.2]], railway="disused"))
        self.osm("rail_stations", pt(34.6, 2.2, name="East", railway="station"), pt(34.6005, 2.2, railway="station"))
        self.osm("harbours", pt(34.2, 2.2, name="Lake port", harbour="yes"))

    def test_inside_around_and_nearest(self):
        run = self.run_analysis({"around_km": 50})
        self.assertAlmostEqual(self.metric(run, "rail_km"), 11.1, delta=0.1)   # no siding, no disused line
        self.assertAlmostEqual(self.metric(run, "nearest_station"), 11.1, delta=0.1)
        self.assertIn("east", self.output(run, "nearest_station")["note"])
        self.assertAlmostEqual(self.metric(run, "nearest_airport"), 111.1, delta=1)   # beyond the distance looked at
        near = {r["kind"]: r for r in self.table(run, "nearest")}
        self.assertEqual(near["International seaport"]["name"], "Mombasa")
        self.assertEqual(near["International seaport"]["direction"], "south-east")
        self.assertEqual(near["Airport or airstrip, any size"]["name"], "Inside strip")
        hubs = {r["name"]: r["kind"] for r in self.table(run, "hubs_list")}
        self.assertEqual(hubs, {"Inside strip": "Small airport or airstrip", "East": "Railway station", "Lake port": "Harbour"})
        rail = {r["kind"]: r for r in self.table(run, "rail")}
        self.assertAlmostEqual(rail["Not in use"]["km_in"], 11.1, delta=0.1)
        self.assertEqual(rail["Railway in use"]["km"], 22.2)
        self.assertIsNotNone(self.output(run, "hubs").get("fit"))

    def test_only_scheduled_airports(self):
        run = self.run_analysis({"around_km": 200, "airports": "scheduled"})
        self.assertEqual([r["name"] for r in self.table(run, "hubs_list") if "airport" in r["kind"]], ["Far International"])

    def test_nothing_mapped(self):
        for layer in ("railways", "rail_unused", "rail_stations", "harbours"):
            self.osm(layer)
        run = self.run_analysis({"around_km": 0, "airports": "scheduled"})
        self.assertEqual(self.table(run, "hubs_list"), [])
        self.assertIn("No railway in use is mapped in the area or within 200 km", run.summary)
