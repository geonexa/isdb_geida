"""Tests for the terrain profile on synthetic slopes, and for its helpers."""
import csv
import math
from unittest import mock

import numpy as np
from shapely.geometry import LineString

from apps.analysis.core.manifest import parse_line
from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.ops import profile

M_PER_DEG_LON = 111_320 * math.cos(math.radians(2.25))
EAST = [[34.1, 2.25], [34.3, 2.25]]           # 22.2 km due east


class TestTerrainProfile(AnalysisTestCase):
    analysis_id = "terrain_profile"

    def slope(self, func):
        """Elevation from metres east of 34.1."""
        self.synthetic_dataset("elevation", lambda lon, lat: func((lon - 34.1) * M_PER_DEG_LON))

    def test_steady_climb(self):
        self.slope(lambda x: 500 + 0.05 * x)
        run = self.run_analysis({"line": EAST, "limit": 8})
        self.assertAlmostEqual(self.metric(run, "length"), 22.25, delta=0.1)
        self.assertAlmostEqual(self.metric(run, "climb"), 1112, delta=8)
        self.assertEqual((self.metric(run, "descent"), self.metric(run, "over_limit")), (0, 0))
        self.assertAlmostEqual(self.table(run, "gradients")[1]["share"], 100, delta=0.5)     # 5 %: moderate for a limit of 8 %
        self.assertIn("No section", self.output(run, "steep_sections")["note"])
        points = self.output(run, "profile")["series"][0]["points"]
        self.assertLessEqual(len(points), 401)
        self.assertEqual(len({p[0] for p in points}), len(points))
        self.assertAlmostEqual(points[0][1], 500, delta=3)
        places = self.output(run, "profile")["places"]          # one per point, evenly along the line
        self.assertEqual(len(places), len(points))
        self.assertAlmostEqual(places[0][0], 34.1, places=5)
        self.assertAlmostEqual((places[100][0] - 34.1) * M_PER_DEG_LON / 1000, float(points[100][0]), delta=0.03)

    def test_steep_section_is_found(self):
        # Flat, then 12 % up from km 5 to km 6, flat, 15 % down from km 10 to km 10.5
        self.slope(lambda x: 500 + 0.12 * np.clip(x - 5000, 0, 1000) - 0.15 * np.clip(x - 10000, 0, 500))
        run = self.run_analysis({"line": EAST, "limit": 8})
        up, down = self.table(run, "steep_sections")
        self.assertAlmostEqual(up["from"], 5, delta=0.12)
        self.assertAlmostEqual(up["to"], 6, delta=0.12)
        self.assertAlmostEqual(up["max"], 12, delta=0.8)
        self.assertEqual((up["direction"], down["direction"]), ("Uphill", "Downhill"))
        self.assertAlmostEqual(self.metric(run, "climb"), 120, delta=3)
        self.assertAlmostEqual(self.metric(run, "descent"), 75, delta=3)
        with open(run.workdir / "profile.csv", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertAlmostEqual(float(rows[-1]["distance_m"]), 22250, delta=100)
        self.assertTrue((run.workdir / "profile.gpkg").exists())

    def test_layer_with_several_lines(self):
        self.slope(lambda x: 500 + 0 * x)
        fc = {"features": [{"geometry": {"type": "LineString", "coordinates": c}} for c in
                           ([[34.1, 2.25], [34.15, 2.25]], [[34.15, 2.25], [34.2, 2.25]], [[34.3, 2.3], [34.31, 2.3]])]}
        with mock.patch("apps.projects.project_layers.vector_layer_features", return_value=fc):
            run = self.run_analysis({"source": "layer", "layer": "run-1-road"})
        self.assertAlmostEqual(self.metric(run, "length"), 11.1, delta=0.1)     # the two joined ones
        self.assertIn("2 separate lines", run.summary)

    def test_layer_is_named_in_the_settings(self):
        from apps.analysis.core.manifest import settings_text
        self.slope(lambda x: 500 + 0 * x)
        run = self.run_analysis({"line": EAST})
        shown = dict(settings_text(run.module.manifest, {"source": "layer", "layer": f"run-{run.pk}-line"}))
        self.assertEqual(shown["Line layer"], f"Gradient along the line (Terrain profile, run #{run.pk})")
        self.assertEqual(dict(settings_text(run.module.manifest, {"layer": "run-0-line"}))["Line layer"], "run-0-line")

    def test_problems_are_explained(self):
        self.slope(lambda x: 500 + 0 * x)
        self.assertIn("Draw a line", self.run_analysis(expect="failed").error)
        self.assertIn("only", self.run_analysis({"line": [[34.2, 2.2], [34.2003, 2.2]]}, expect="failed").error)
        self.assertIn("300 km", self.run_analysis({"line": [[34.2, 2.2], [38, 2.2]]}, expect="failed").error)

    def test_form_values(self):
        from apps.analysis.core.manifest import settings_text
        from apps.analysis.models import Module
        from apps.analysis.views import _clean_params
        from apps.analysis.core.registry import sync_modules
        sync_modules()
        m = Module.objects.get(pk="terrain_profile").manifest
        out, errs = _clean_params(m, {"line": "[[34.1, 2.25], [34.3, 2.25]]"}, area=self.project.area.geom)
        self.assertEqual((out["line"], errs), (EAST, {}))
        self.assertNotIn("layer", out)
        self.assertIn(("Line on the map", "2 points drawn on the map"), settings_text(m, out))
        self.assertIn("two points", _clean_params(m, {"line": "[[34.1, 2.25]]"})[1]["line"])
        self.assertIn("km from the area", _clean_params(m, {"line": [[10, 2], [11, 2]]}, area=self.project.area.geom)[1]["line"])


class TestProfileHelpers(AnalysisTestCase):
    analysis_id = "terrain_profile"

    def test_parse_line(self):
        self.assertEqual(parse_line([[1, 2], [1, 2], [3, 4]]), [[1, 2], [3, 4]])
        for bad in (None, "", "x", [], [[1, 2]], [[1, 2], [1, 2]], [[1, 2], [300, 4]], [[1, 2], "3,4x"], {"a": 1}):
            self.assertIsNone(parse_line(bad), bad)

    def test_climb_ignores_noise(self):
        rng = np.random.default_rng(1)
        self.assertEqual(profile.climb(100 + rng.uniform(-1, 1, 3000), 5), (0, 0))
        self.assertEqual(profile.climb(np.array([0, 50, 48, 100, 20, 23, 60.0]), 5), (140, 80))
        self.assertEqual(profile.climb(np.array([10, 0, np.nan, 30.0]), 5), (30, 10))
        self.assertEqual(profile.climb(np.array([np.nan, 3.0]), 5), (0, 0))

    def test_steps_and_runs(self):
        self.assertEqual(profile.runs([0, 1, 1, 0, 1]), [(1, 3), (4, 5)])
        self.assertAlmostEqual(profile.chart_step(22.2, 400), 0.1)
        for km in (0.13, 1.7, 22.2, 299):
            step = profile.chart_step(km, 400)
            every = profile.chart_ticks(km, step)
            self.assertLessEqual(km / (every * step), 8.01)
        d, pts = profile.stations(LineString([(0, 0), (100, 0)]), 30)
        self.assertEqual((len(d), d[-1], pts[-1].tolist()), (5, 100, [100, 0]))
        self.assertTrue(np.allclose(profile.smooth(np.arange(10.0), 5), np.arange(10.0)))
