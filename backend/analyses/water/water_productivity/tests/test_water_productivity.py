"""Water productivity on made-up data: 90 % of the area at 1 kg/m³, 10 % at 2 kg/m³, 500 mm of water."""
from unittest import mock

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.core.wapor_fixtures import fake_periods, reader

data = reader(lambda p, t, lon, lat: 500.0 if p in ("AETI", "T") else np.where(lon < 34.45, 1.0, 2.0))


@mock.patch("apps.analysis.data.wapor.periods", fake_periods)
@mock.patch("apps.analysis.data.wapor.read_window", data)
class WaterProductivityTests(AnalysisTestCase):
    analysis_id = "water_productivity"

    def test_target_gap_and_gains(self):
        run = self.run_analysis({"land": "all", "target": 95, "start": "2020", "end": "2025"})
        self.assertAlmostEqual(self.metric(run, "productivity"), 1.1, delta=0.01)
        self.assertEqual(self.metric(run, "target"), 2)
        self.assertEqual(self.metric(run, "gap"), 45)
        km2 = self.table(run, "per_zone")[0]["km2"]
        # 90 % of the land, 1 kg/m³ more on 5,000 m³/ha = 5 t/ha; or half of its 5,000 m³/ha saved
        self.assertAlmostEqual(self.metric(run, "biomass_gain"), 0.9 * km2 * 100 * 5, delta=km2 * 3)
        self.assertAlmostEqual(self.metric(run, "water_saving"), 0.9 * km2 * 100 * 2500 / 1e6, delta=km2 * 0.0015)

    def test_net_productivity_uses_transpiration(self):
        run = self.run_analysis({"product": "NBWP", "land": "all"})
        self.assertIn("used by plants", run.summary)
        self.assertTrue(any("Transpiration" in d["title"] for d in run.datasets))
