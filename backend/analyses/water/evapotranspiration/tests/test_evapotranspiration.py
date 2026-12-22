"""Evapotranspiration on made-up data: months, one year, the average of years, and the parts."""
from unittest import mock

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.core.wapor_fixtures import fake_periods, reader

YEAR = {"AETI": 1000, "T": 700, "E": 250, "I": 50}
MONTH = 80.0


def value(product, period, lon, lat):
    if len(period) == 4:
        return YEAR[product] + (int(period) - 2025) * 10       # each year differs, so a wrong or averaged year shows
    return MONTH if len(period) == 7 else 2.0                  # dekads: 2 mm a day


et = reader(value)


@mock.patch("apps.analysis.data.wapor.periods", fake_periods)
@mock.patch("apps.analysis.data.wapor.read_window", et)
class EvapotranspirationTests(AnalysisTestCase):
    analysis_id = "evapotranspiration"

    def rasters(self, run):
        return [o["title"] for o in run.outputs if o["type"] == "raster"]

    def test_one_whole_year_and_its_parts(self):
        run = self.run_analysis({"product": "AETI", "year": "2023", "step": "A"})
        self.assertEqual(self.metric(run, "total"), 980)
        self.assertEqual(self.rasters(run), ["Actual evapotranspiration and interception, 2023"])
        self.assertEqual(self.metric(run, "plant_share"), round(100 * 680 / (680 + 230 + 30)))
        self.assertNotIn("average", run.summary.lower())
        self.assertNotIn("series", [o["name"] for o in run.outputs])

    def test_the_latest_complete_year_by_default(self):
        self.assertEqual(self.metric(self.run_analysis({}), "total"), 1000)

    def test_month_by_month_with_a_map_each(self):
        run = self.run_analysis({"product": "T", "year": "2024", "step": "M"})
        self.assertEqual([r["mm"] for r in self.table(run, "values")][:4], [62.0, 58.0, 62.0, 60.0])     # 31, 29, 31, 30 days
        self.assertEqual(self.metric(run, "total"), 732)
        self.assertEqual(len(self.rasters(run)), 13)
        self.assertIn("passed through plants", run.summary)

    def test_the_running_year_so_far(self):
        run = self.run_analysis({"product": "AETI", "year": "2026", "step": "M"})
        self.assertEqual(self.metric(run, "total"), 800)
        self.assertIn("January to October 2026", run.summary)

    def test_the_average_of_several_years(self):
        run = self.run_analysis({"product": "AETI", "step": "AVG", "start": "2020", "end": "2024"})
        self.assertEqual(self.metric(run, "total"), 970)                        # 950, 960, ... 990
        self.assertEqual([r["mm"] for r in self.table(run, "values")], [950, 960, 970, 980, 990])
        self.assertEqual(self.rasters(run), ["Annual average actual evapotranspiration and interception, 2020 to 2024"])
        self.assertAlmostEqual(self.output(run, "total_map")["stats"]["mean"], 970, places=2)
        self.assertEqual(self.metric(run, "plant_share"), round(100 * 670 / (670 + 220 + 20)))
        self.assertIn("per year on average", run.summary)

    def test_a_missing_file_stops_the_run(self):
        with mock.patch("apps.analysis.data.wapor.read_window", lambda m, t, b: None if t == "2024-05" else et(m, t, b)):
            run = self.run_analysis({"product": "AETI", "year": "2024", "step": "M"}, expect="failed")
        self.assertIn("2024-05", run.error)
