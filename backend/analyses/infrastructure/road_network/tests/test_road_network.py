import json

from apps.analysis.core.testing import AnalysisTestCase

# Area of the test project: 34.0 to 34.5 E, 2.0 to 2.5 N (0.1 degree is about 11.1 km).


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


class RoadNetworkTests(Osm):
    analysis_id = "road_network"

    def test_length_inside_the_area(self):
        self.osm("roads", line([[34.4, 2.2], [34.6, 2.2]], highway="primary", surface="asphalt"),  # half outside
                 line([[34.1, 2.1], [34.1, 2.2]], highway="track", surface="dirt"), line([[34.2, 2.1], [34.2, 2.2]], highway="residential"))
        run = self.run_analysis()
        self.assertAlmostEqual(self.metric(run, "major_km"), 11.1, delta=0.1)
        self.assertAlmostEqual(self.metric(run, "km"), 33.4, delta=0.2)
        self.assertEqual(self.metric(run, "paved_share"), 50)
        self.assertIn("67% of the length", self.output(run, "paved_share")["note"])

    def test_no_paved_share_when_no_surface_is_mapped(self):
        self.osm("roads", line([[34.2, 2.1], [34.2, 2.2]], highway="residential"))
        run = self.run_analysis()
        self.assertNotIn("paved_share", [o["name"] for o in run.outputs])
        self.assertIn("surfaces are not mapped", run.summary)
