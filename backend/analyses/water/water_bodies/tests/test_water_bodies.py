"""Rivers and water bodies on made-up maps: totals, distances, satellite water that OpenStreetMap lacks."""
import json
from unittest import mock

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data import surface_water as J
from apps.analysis.data.base import DatasetUnavailable

KM = 111.195         # km per degree


def box(w, s, size):
    return {"type": "Polygon", "coordinates": [[[w, s], [w + size, s], [w + size, s + size], [w, s + size], [w, s]]]}


def satellite(*boxes):
    """A J.read that saw water 90 % of the time in the boxes (w, s, size)."""
    def read(what, bbox):
        g = J.grid(bbox)
        lon = g.transform.c + (np.arange(g.shape[1]) + 0.5) * J.RES
        lat = g.transform.f - (np.arange(g.shape[0]) + 0.5) * J.RES
        lon, lat = np.meshgrid(lon, lat)
        out = np.zeros(g.shape, "uint8")
        for w, s, size in boxes:
            out[(lon > w) & (lon < w + size) & (lat > s) & (lat < s + size)] = 90
        return out
    return read


class WaterBodiesTests(AnalysisTestCase):
    analysis_id = "water_bodies"
    area_bbox = (34.0, 2.0, 34.2, 2.2)

    def osm(self, lines=(), shapes=()):
        for name, feats in (("osm_waterways", lines), ("osm_water_bodies", shapes)):
            path = self._tmp / f"{name}.geojson"
            path.write_text(json.dumps({"type": "FeatureCollection", "features": [
                {"type": "Feature", "properties": p, "geometry": g} for p, g in feats]}))
            self.use_dataset(name, path)

    def setUp(self):
        self.osm([({"waterway": "river", "name": "Awoja"}, {"type": "LineString", "coordinates": [[34.1, 1.98], [34.1, 2.1]]}),
                  ({"waterway": "stream"}, {"type": "LineString", "coordinates": [[34.05, 2.05], [34.05, 2.06]]}),
                  ({"waterway": "river", "name": "Outside"}, {"type": "LineString", "coordinates": [[34.22, 2.0], [34.22, 2.2]]})],
                 [({"natural": "water", "water": "lake", "name": "Bisina"}, box(34.15, 2.15, 0.01)),
                  ({"landuse": "reservoir"}, box(34.15, 2.15, 0.01)),                       # the same water mapped twice
                  ({"natural": "water", "water": "pond"}, box(34.02, 2.02, 0.0005))])       # 0.3 ha: too small

    @mock.patch("apps.analysis.data.surface_water.read", satellite((34.15, 2.15, 0.01), (34.05, 2.15, 0.005), (34.215, 2.1, 0.005)))
    def test_lengths_sizes_and_unmapped_water(self):
        run = self.run_analysis({"min_ha": 1})
        self.assertAlmostEqual(self.metric(run, "line_km"), 0.11 * KM, delta=0.15)
        self.assertAlmostEqual(self.metric(run, "river_km"), 0.10 * KM, delta=0.15)
        lake, seen = (0.01 * KM) ** 2, (0.005 * KM) ** 2
        self.assertAlmostEqual(self.metric(run, "water_km2"), lake + seen, delta=0.1)     # the lake once, not twice
        self.assertEqual(self.metric(run, "bodies"), 3)
        kinds = {r["kind"]: r for r in self.table(run, "by_kind")}
        self.assertEqual(kinds["Seen by satellite only"]["n"], 1)
        self.assertNotIn("Pond", kinds)
        rows = {r["name"]: r for r in self.table(run, "rivers_list")}
        self.assertAlmostEqual(rows["Awoja"]["km"], 0.12 * KM, delta=0.15)
        self.assertEqual(rows["Outside"]["km_in"], 0)
        self.assertAlmostEqual(rows["Outside"]["away"], 0.02 * KM, delta=0.1)
        outside = [r for r in self.table(run, "bodies_list") if r["away"] > 0]
        self.assertEqual(len(outside), 1)
        self.assertAlmostEqual(outside[0]["lon"], 34.2175, delta=0.003)
        self.assertIn("Awoja", run.summary)
        self.assertIn("fit", self.output(run, "water"))

    def test_only_openstreetmap_inside_the_area(self):
        with mock.patch("apps.analysis.data.surface_water.read", side_effect=AssertionError("not needed")):
            run = self.run_analysis({"satellite": 0, "around_km": 0, "lines": "main"})
        self.assertAlmostEqual(self.metric(run, "line_km"), 0.10 * KM, delta=0.15)
        self.assertEqual([r["name"] for r in self.table(run, "rivers_list")], ["Awoja"])
        self.assertNotIn("fit", self.output(run, "rivers"))

    @mock.patch("apps.analysis.data.surface_water.read", side_effect=DatasetUnavailable("JRC is down."))
    def test_satellite_data_down(self, _):
        run = self.run_analysis({})
        self.assertEqual(self.metric(run, "bodies"), 3)                    # with the small pond
        self.assertIn("JRC is down", run.log)

    @mock.patch("apps.analysis.data.surface_water.read", satellite((34.22, 2.1, 0.005)))
    def test_nothing_inside_names_the_nearest(self):
        self.osm()
        run = self.run_analysis({})
        self.assertEqual(self.metric(run, "bodies"), 0)
        self.assertAlmostEqual(self.metric(run, "nearest"), 0.02 * KM, delta=0.1)
        self.assertIn("nearest is", run.summary)

    @mock.patch("apps.analysis.data.surface_water.read", satellite())
    def test_no_water_at_all(self):
        self.osm()
        run = self.run_analysis({})
        self.assertIn("No water body", run.summary)
        self.assertEqual([o["name"] for o in run.outputs if o["type"] == "vector"], [])
