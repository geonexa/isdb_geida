import json

from apps.analysis.core.testing import AnalysisTestCase

# Area of the test project: 34.0 to 34.5 E, 2.0 to 2.5 N (0.1 degree is about 11.1 km).


def pt(lon, lat, **p):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": p}


class Osm(AnalysisTestCase):
    def osm(self, layer, *features):
        """Serve features as an OpenStreetMap layer."""
        for i, f in enumerate(features):
            f["properties"].setdefault("osm_id", f"node/{i + 1}")
        path = self._tmp / f"{layer}.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": list(features)}))
        self.use_dataset(f"osm_{layer}", path)


class PublicFacilitiesTests(Osm):
    analysis_id = "public_facilities"

    def setUp(self):
        self.osm("public_services", pt(34.1, 2.1, name="Police post", amenity="police"), pt(34.2, 2.1, name="District office", office="government"),
                 pt(34.3, 2.1, name="Post", amenity="post_office"), pt(35.1, 2.1, name="Outside", amenity="police"))
        self.osm("markets", pt(34.1, 2.2, name="Main market", amenity="marketplace"))
        self.osm("finance", pt(34.1, 2.3, name="Bank", amenity="bank"), pt(34.1, 2.4, amenity="atm"))
        self.osm("worship", pt(34.4, 2.4, name="Mosque", amenity="place_of_worship", religion="muslim"))

    def test_all_groups(self):
        run = self.run_analysis()
        self.assertEqual(self.metric(run, "count"), 7)
        groups = {r["name"]: r["group"] for r in self.table(run, "list")}
        self.assertEqual(groups["Police post"], "Police, fire and courts")
        self.assertEqual(groups["District office"], "Government offices")
        self.assertEqual(groups["Bank"], "Banks and money transfer")
        self.assertEqual(len(self.output(run, "points")["style"]["classes"]), 6)

    def test_one_group(self):
        run = self.run_analysis({"facilities": "admin"})
        self.assertEqual({r["kind"] for r in self.table(run, "list")}, {"Police", "Government office"})
        self.assertIn("government offices, police stations and courts", run.summary)
        self.assertEqual(self.metric(self.run_analysis({"facilities": "markets"}), "count"), 1)
