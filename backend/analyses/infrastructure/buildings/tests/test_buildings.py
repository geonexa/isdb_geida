import json
from unittest import mock

from apps.analysis.core.registry import load_run_function
from apps.analysis.core.testing import AnalysisTestCase

# Area of the test project: 34.0 to 34.5 E, 2.0 to 2.5 N (0.1 degree is about 11.1 km).


class Osm(AnalysisTestCase):
    def osm(self, layer, *features):
        """Serve features as an OpenStreetMap layer."""
        for i, f in enumerate(features):
            f["properties"].setdefault("osm_id", f"node/{i + 1}")
        path = self._tmp / f"{layer}.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": list(features)}))
        self.use_dataset(f"osm_{layer}", path)


def house(lon, lat, d=0.0002, **p):
    ring = [[lon, lat], [lon + d, lat], [lon + d, lat + d], [lon, lat + d], [lon, lat]]
    return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]}, "properties": p}


class BuildingsTests(Osm):
    analysis_id = "buildings"

    def setUp(self):
        self.osm("buildings", *[house(34.1 + i / 1000, 2.1, building="house") for i in range(8)], house(34.3, 2.3, building="yes"),
                 house(34.9, 2.3, building="yes"))

    def test_counts_and_types(self):
        run = self.run_analysis()
        self.assertEqual(self.metric(run, "count"), 9)
        self.assertEqual({r["kind"]: r["count"] for r in self.table(run, "by_kind")}, {"Residential": 8, "Not specified": 1})

    def test_a_large_city_has_the_density_map_only(self):
        def small(module_id):
            run = load_run_function(module_id)
            run.__globals__.update(MAX_POINTS=5, MAX_FOOTPRINTS=3)
            return run

        with mock.patch("apps.analysis.core.runner.load_run_function", small):
            run = self.run_analysis()
        names = [o["name"] for o in run.outputs]
        self.assertIn("density", names)
        self.assertNotIn("footprints", names)
