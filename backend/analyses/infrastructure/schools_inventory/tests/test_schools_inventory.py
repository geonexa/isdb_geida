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


class SchoolsInventoryTests(Osm):
    analysis_id = "schools_inventory"

    def test_levels_from_tags_and_names(self):
        self.osm("schools", pt(34.1, 2.1, name="Alpha", amenity="school", **{"isced:level": "2;3"}),
                 pt(34.1, 2.2, name="Beta Primary School", amenity="school"),
                 pt(34.2, 2.2, name="Gamma Nursery and Primary School", amenity="school"),
                 pt(34.3, 2.2, name="Lycée Delta", amenity="school"), pt(34.4, 2.2, name="Sunrise", amenity="school"),
                 pt(34.4, 2.4, name="Epsilon", amenity="university"), pt(35.0, 2.2, name="Outside", amenity="school"))
        run = self.run_analysis()
        self.assertEqual({r["name"]: r["kind"] for r in self.table(run, "list")}, {
            "Alpha": "Secondary", "Beta Primary School": "Primary", "Gamma Nursery and Primary School": "Pre-primary + Primary",
            "Lycée Delta": "Secondary", "Sunrise": "School (level not mapped)", "Epsilon": "Tertiary"})
        style = self.output(run, "points")["style"]
        self.assertEqual(style["property"], "group")
        self.assertEqual([c["value"] for c in style["classes"]],
                         ["Primary", "Secondary", "Post-secondary or tertiary", "Several levels", "Level not mapped"])

    def test_a_school_mapped_twice_counts_once(self):
        self.osm("schools", pt(34.1, 2.1, name="Alpha Primary", amenity="school"), pt(34.1005, 2.1005, name="ALPHA  primary", amenity="school"),
                 pt(34.2, 2.2, name="Alpha Primary", amenity="school"),   # another school of that name
                 pt(34.3, 2.3, amenity="school"), pt(34.3002, 2.3, amenity="school"))  # no names: can't tell
        self.assertEqual(self.metric(self.run_analysis(), "count"), 4)

    def test_none_mapped(self):
        self.osm("schools")
        run = self.run_analysis()
        self.assertEqual(self.metric(run, "count"), 0)
        self.assertNotIn("named", [o["name"] for o in run.outputs])
