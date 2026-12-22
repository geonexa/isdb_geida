"""Water stress on made-up data: half the area meets 30 % of the demand, the other half 80 %."""
from unittest import mock

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.core.wapor_fixtures import fake_periods, reader

data = reader(lambda p, t, lon, lat: 100.0 if p == "RET" else np.where(lon < 34.25, 30.0, 80.0))


@mock.patch("apps.analysis.data.wapor.periods", fake_periods)
@mock.patch("apps.analysis.data.wapor.read_window", data)
class WaterStressTests(AnalysisTestCase):
    analysis_id = "et_deficit"

    def test_share_of_the_demand_and_land_short_of_water(self):
        run = self.run_analysis({"step": "M", "start": "2024-01", "end": "2024-12"})
        self.assertEqual(self.metric(run, "met"), 55)
        self.assertAlmostEqual(self.metric(run, "deficit"), 45, delta=0.3)
        self.assertEqual(self.metric(run, "short_share"), 50)
        classes = {r["label"]: r["share"] for r in self.table(run, "classes")}
        self.assertAlmostEqual(classes["20–40%"], 50, delta=0.5)
        self.assertAlmostEqual(classes["80% or more"], 50, delta=0.5)

    def test_cropland_only(self):
        self.synthetic_dataset("landcover", lambda lon, lat: np.where(lon < 34.25, 40, 10), year=2021)
        run = self.run_analysis({"land": "crop", "step": "A"})
        self.assertEqual(self.metric(run, "met"), 30)
        self.assertEqual(self.metric(run, "short_share"), 100)

    def test_no_cropland_is_explained(self):
        self.synthetic_dataset("landcover", lambda lon, lat: np.full(lon.shape, 10), year=2021)
        run = self.run_analysis({"land": "crop", "step": "A"}, expect="failed")
        self.assertIn("no cropland", run.error)
