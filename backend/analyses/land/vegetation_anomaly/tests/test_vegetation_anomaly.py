"""Vegetation against normal on made-up years: the west half does worse than normal in 2022, the east half as usual."""
from unittest import mock

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data import modis


def fake_year(band, year, bbox):
    rows, cols = modis.grid(band, bbox).shape
    days = np.array(modis.slots(band))
    curve = 0.5 + 0.2 * np.sin(days / 365 * 2 * np.pi)
    a = np.broadcast_to(curve[:, None, None], (len(days), rows, cols)).astype("float32").copy()
    a += ((year % 5) - 2) * 0.02                            # normal years: -0.04 to +0.04 around the curve
    if year == 2022:
        a[:] = curve[:, None, None]
        a[:, :, : cols // 2] -= 0.1
        a[3] = np.nan                                       # a cloudy date
    return a


@mock.patch("apps.analysis.data.modis.read_year", fake_year)
class VegetationAnomalyTests(AnalysisTestCase):
    analysis_id = "vegetation_anomaly"
    area_bbox = (34.0, 2.0, 34.1, 2.1)
    PARAMS = {"year": "2022", "base_start": "2001", "base_end": "2020"}

    def test_difference_from_normal(self):
        run = self.run_analysis(self.PARAMS)
        years = {p[0]: p[1] for p in self.output(run, "years")["series"][0]["points"]}
        self.assertAlmostEqual(years["2022"], -0.05, delta=0.006)            # half the area is 0.1 lower
        self.assertAlmostEqual(years["2004"], 0.04, delta=0.002)
        stats = self.output(run, "anomaly_map")["stats"]
        self.assertAlmostEqual(stats["min"], -0.1, delta=0.005)
        self.assertAlmostEqual(stats["max"], 0, delta=0.005)
        self.assertAlmostEqual(self.metric(run, "poor_share"), 50, delta=5)
        self.assertEqual(self.metric(run, "rank"), "21st of 21")             # the least green
        self.assertIn("less green than normal", run.summary)

    def test_a_cloudy_date_is_a_gap_not_a_loss(self):
        run = self.run_analysis({**self.PARAMS, "season": "jan_mar"})
        points = self.output(run, "profile")["series"][0]["points"]
        self.assertIsNone(points[3][1])
        years = {p[0]: p[1] for p in self.output(run, "years")["series"][0]["points"]}
        self.assertAlmostEqual(years["2022"], -0.05, delta=0.006)
        self.assertIn("January to March 2022", run.summary)

    def test_too_few_normal_years(self):
        run = self.run_analysis({"year": "2022", "base_start": "2018", "base_end": "2020"}, expect="failed")
        self.assertIn("at least 5 normal years", run.error)

    def test_the_chosen_year_is_not_part_of_its_normal(self):
        run = self.run_analysis({"year": "2004", "base_start": "2001", "base_end": "2010"})
        years = {p[0]: p[1] for p in self.output(run, "years")["series"][0]["points"]}
        self.assertEqual(sum(v is not None for v in years.values()), 10)
        self.assertGreater(years["2004"], 0.04)
