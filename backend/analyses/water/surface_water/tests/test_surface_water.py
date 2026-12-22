"""Surface water on made-up yearly maps: a lake that is there, one that dries up, one that JRC only adds in 2016."""
from unittest import mock

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data import surface_water as J

LAKES = {"kept": slice(0, 40), "dried": slice(40, 60), "new": slice(60, 70)}      # columns, 100 rows each


def fake_read(what, bbox):
    a = np.zeros(J.grid(bbox).shape, "uint8")
    box = lambda name: (slice(100, 200), slice(100 + LAKES[name].start, 100 + LAKES[name].stop))      # noqa: E731
    if what == "occurrence":
        for name in LAKES:
            a[box(name)] = 50
        return a
    if what == 2003:
        return a                                       # nothing seen that year
    a[box("kept")] = J.PERMANENT
    a[box("dried")] = J.SEASONAL if what < 2010 else J.LAND
    if what >= 2016:
        a[box("new")] = J.SEASONAL                     # blank before
    return a


@mock.patch("apps.analysis.data.surface_water.read", fake_read)
class SurfaceWaterTests(AnalysisTestCase):
    analysis_id = "surface_water"
    area_bbox = (34.0, 2.0, 34.1, 2.1)
    KM2 = 0.00025 ** 2 * 111.195 ** 2 * np.cos(np.radians(2.07)) * 100       # of one column of 100 pixels

    def test_change_between_the_ends(self):
        run = self.run_analysis({"start": "2000", "end": "2021"})
        self.assertAlmostEqual(self.metric(run, "permanent"), 40 * self.KM2, delta=0.01)
        self.assertAlmostEqual(self.metric(run, "seasonal"), 10 * self.KM2, delta=0.01)
        self.assertAlmostEqual(self.metric(run, "lost"), 20 * self.KM2, delta=0.01)
        self.assertAlmostEqual(self.metric(run, "gained"), 10 * self.KM2, delta=0.01)      # blank before 2016 is land
        rows = {r["year"]: r for r in self.table(run, "values")}
        self.assertIsNone(rows[2003]["total"])                                               # a gap, not zero water
        self.assertEqual(rows[2005]["seen"], 100)
        often = self.output(run, "often")["stats"]                                            # of 21 years seen
        self.assertAlmostEqual(often["max"], 100, places=2)
        self.assertAlmostEqual(often["min"], 100 * 6 / 21, places=2)
        self.assertEqual(next(o["name"] for o in run.outputs if o["type"] == "raster"), "often")

    def test_one_year(self):
        run = self.run_analysis({"start": "2021", "end": "2021"})
        names = [o["name"] for o in run.outputs]
        self.assertIn("year", names)
        self.assertNotIn("change", names)

    def test_a_year_nobody_saw(self):
        run = self.run_analysis({"start": "2003", "end": "2003"}, expect="failed")
        self.assertIn("saw too little", run.error)

    def test_the_grid_lines_up_with_jrc(self):
        g = J.grid((34.0, 2.0, 34.1, 2.1))
        self.assertAlmostEqual((g.transform.c + 180) / J.RES % 1, 0, places=6)
        self.assertTrue(J._url(2021, 280000, 840000).endswith("yearlyClassification2021_0000280000-0000840000.tif"))
        self.assertIn("occurrence_30E_10N", J._url("occurrence", 280000, 840000))
