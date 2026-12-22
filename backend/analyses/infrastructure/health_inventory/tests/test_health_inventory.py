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


class HealthInventoryTests(Osm):
    analysis_id = "health_inventory"

    def test_type_from_tags_and_name(self):
        self.osm("health", pt(34.1, 2.1, name="Alpha Hospital", amenity="hospital"), pt(34.1, 2.2, name="ALWA HC III", amenity="hospital"),
                 pt(34.2, 2.1, name="Beta Hospital Clinic", amenity="hospital"), pt(34.2, 2.2, name="Poste de santé Gamma", amenity="hospital"),
                 pt(34.3, 2.2, amenity="hospital"), pt(34.4, 2.2, name="Delta", healthcare="health_post"),
                 pt(34.4, 2.4, name="Epsilon", amenity="doctors"))
        run = self.run_analysis()
        self.assertEqual({r["name"]: r["kind"] for r in self.table(run, "list")}, {
            "Alpha Hospital": "Hospital", "ALWA HC III": "Clinic / health centre", "Beta Hospital Clinic": "Hospital",
            "Poste de santé Gamma": "Health post", "(unnamed)": "Hospital", "Delta": "Health post", "Epsilon": "Doctor"})
        self.assertIn("3 are hospitals", run.summary)
        self.assertEqual(self.output(run, "points")["style"]["property"], "kind")
