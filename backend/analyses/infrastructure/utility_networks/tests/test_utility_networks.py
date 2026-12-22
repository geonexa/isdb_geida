import json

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


class UtilityNetworksTests(Osm):
    analysis_id = "utility_networks"

    def setUp(self):
        self.osm("telecoms", pt(34.1, 2.1, man_made="mast", **{"tower:type": "communication"}), pt(34.6, 2.1, name="Exchange", telecom="exchange"))
        self.osm("water_utilities", pt(34.7, 2.2, name="Town works", man_made="water_works"))
        self.osm("pipelines", line([[34.4, 2.2], [34.6, 2.2]], man_made="pipeline", substance="water"),
                 line([[34.4, 2.3], [34.45, 2.3]], man_made="pipeline", substance="fuel"))

    def test_sites_and_pipelines(self):
        run = self.run_analysis()
        self.assertEqual((self.metric(run, "telecoms"), self.metric(run, "water")), (1, 0))
        self.assertAlmostEqual(self.metric(run, "nearest_water"), 22.2, delta=0.1)
        self.assertAlmostEqual(self.metric(run, "pipeline_km"), 16.7, delta=0.1)
        by = {r["kind"]: r for r in self.table(run, "by_kind")}
        self.assertAlmostEqual(by["Pipeline: water"]["km_in"], 11.1, delta=0.1)
        self.assertEqual((by["Exchange or data centre"]["n_in"], by["Exchange or data centre"]["n"]), (0, 1))
        self.assertIn("No water or wastewater works are mapped in the area", run.summary)

    def test_one_network(self):
        run = self.run_analysis({"networks": "pipelines", "around_km": 0})
        names = [o["name"] for o in run.outputs]
        self.assertIn("pipelines_map", names)
        self.assertNotIn("sites", names)
        self.assertNotIn("telecoms", names)

    def test_nothing_mapped(self):
        for layer in ("telecoms", "water_utilities", "pipelines"):
            self.osm(layer)
        self.assertIn("none within 200 km either", self.run_analysis().summary)
