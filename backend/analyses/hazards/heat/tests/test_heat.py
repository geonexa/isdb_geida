"""Land temperature on made-up years: 2022 is 2 °C hotter, March is the hottest month, the north is cooler."""
from unittest import mock

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data import modis


def fake_year(band, year, bbox):
    rows, cols = modis.grid(band, bbox).shape
    days = np.array(modis.slots(band))
    a = np.full((len(days), rows, cols), 30.0 if band == "lst_day" else 18.0, "float32")
    a[(days > 60) & (days < 88)] += 8                       # March
    a[:, : rows // 2] -= 4
    return a + (2 if year == 2022 else (year % 3 - 1) * 0.5)


@mock.patch("apps.analysis.data.modis.read_year", fake_year)
class HeatTests(AnalysisTestCase):
    analysis_id = "heat"
    PARAMS = {"year": "2022", "base_start": "2003", "base_end": "2020"}

    def test_day(self):
        run = self.run_analysis(self.PARAMS)
        self.assertEqual(self.metric(run, "anomaly"), "+2.0")
        self.assertEqual(self.metric(run, "hottest"), "March")
        self.assertEqual(self.metric(run, "rank"), "1st of 19")
        stats = self.output(run, "temperature")["stats"]
        self.assertAlmostEqual(stats["max"] - stats["min"], 4, delta=0.1)
        self.assertEqual(len(self.table(run, "values")), 12)
        self.assertIn("2.0 °C hotter than normal", run.summary)

    def test_night_and_season(self):
        run = self.run_analysis({**self.PARAMS, "time": "night", "season": "jul_sep"})
        self.assertAlmostEqual(self.metric(run, "mean"), 18, delta=0.2)      # 18 + 2 - about half of 4
        self.assertEqual([r["month"] for r in self.table(run, "values")], ["July", "August", "September"])
        self.assertIn("July to September 2022", run.summary)
