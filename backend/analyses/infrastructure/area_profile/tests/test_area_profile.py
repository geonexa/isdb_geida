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


class AreaProfileTests(Osm):
    analysis_id = "area_profile"

    def test_every_layer_is_under_a_heading(self):
        layers = ("places", "buildings", "schools", "health", "markets", "worship", "public_services", "finance", "roads", "paths",
                  "railways", "waterways", "water_bodies", "water_points", "power_lines", "power_assets")
        for name in layers:
            self.osm(f"{name}_points" if name == "buildings" else name)
        self.osm("water_points", pt(34.1, 2.1, man_made="water_well"))
        self.osm("places", pt(34.2, 2.2, name="A", place="city"), pt(34.3, 2.2, name="B", place="city"))
        run = self.run_analysis()
        rows = self.table(run, "inventory")
        self.assertEqual(len(rows), len(layers))
        self.assertEqual(list(dict.fromkeys(r["category"] for r in rows)), ["Settlements", "Services", "Transport", "Water", "Power"])
        self.assertEqual({r["layer"]: r["category"] for r in rows}["Water points"], "Water")
        self.assertIn("Settlements: 2 cities", run.summary)
