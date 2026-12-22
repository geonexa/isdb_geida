"""Precipitation on made-up rain: months, one year, the average of years, the site smaller than a pixel."""
from unittest import mock

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.core.wapor_fixtures import fake_periods, reader

# 100 mm a month, 1,200 mm a year; 2025 half as much.
rain = reader(lambda p, t, lon, lat: (1200 if len(t) == 4 else 100) * (0.5 if t[:4] == "2025" else 1))


@mock.patch("apps.analysis.data.wapor.periods", fake_periods)
@mock.patch("apps.analysis.data.wapor.read_window", rain)
class PrecipitationTests(AnalysisTestCase):
    analysis_id = "precipitation"

    def test_one_year(self):
        run = self.run_analysis({"step": "A", "year": "2024"})
        self.assertEqual(self.metric(run, "total"), 1200)
        self.assertAlmostEqual(self.metric(run, "volume"), 1.2 * 3077, delta=20)      # 1 mm on 1 km² = 1,000 m³
        self.assertEqual(self.output(run, "total_map")["resolution_m"], 5000)       # of the rainfall data, not of the drawn map
        self.assertNotIn("values", [o["name"] for o in run.outputs])

    def test_the_average_of_several_years(self):
        run = self.run_analysis({"step": "AVG", "start": "2018", "end": "2025"})
        self.assertEqual(self.metric(run, "total"), 1125)
        self.assertEqual([r["mm"] for r in self.table(run, "values")], [1200] * 7 + [600])
        self.assertAlmostEqual(self.output(run, "total_map")["stats"]["mean"], 1125, places=2)
        self.assertIn("of rain fell per year on average (2018 to 2025)", run.summary)

    def test_months_of_one_year_with_a_map_each(self):
        run = self.run_analysis({"step": "M", "year": "2025"})
        self.assertEqual([r["mm"] for r in self.table(run, "values")], [50] * 12)
        self.assertEqual(self.metric(run, "total"), 600)
        self.assertEqual(sum(o["name"].startswith("map_") for o in run.outputs), 12)

    def test_the_running_year_so_far(self):
        run = self.run_analysis({"step": "M", "year": "2026"})
        self.assertEqual(self.metric(run, "total"), 1000)
        self.assertIn("January to October 2026", run.summary)


@mock.patch("apps.analysis.data.wapor.periods", fake_periods)
@mock.patch("apps.analysis.data.wapor.read_window", reader(lambda p, t, lon, lat: lon * 100))
class SmallSiteTests(AnalysisTestCase):
    analysis_id = "precipitation"
    area_bbox = (34.004, 2.001, 34.006, 2.003)      # 200 m, inside one 5 km pixel

    def test_a_site_smaller_than_a_pixel(self):
        run = self.run_analysis({"step": "A"})
        self.assertAlmostEqual(self.metric(run, "total"), 3402, delta=1)      # the pixel from 34.00° to 34.05°
        stats = self.output(run, "total_map")["stats"]
        self.assertEqual(stats["min"], stats["max"])
