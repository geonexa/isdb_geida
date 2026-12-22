"""The periods offered in run forms: WaPOR from 2018 to two months ago, JRC water by year."""
from datetime import date
from unittest import mock

from django.test import SimpleTestCase

from . import periods, wapor

SPEC = {"name": "start", "type": "period", "source": "wapor", "yearly_when": {"step": ["A"]}, "default": "first", "label": "From"}


class PeriodTests(SimpleTestCase):
    def test_two_months_behind(self):
        for today, latest, year in ((date(2026, 12, 22), "2026-10", 2025), (date(2027, 1, 5), "2026-11", 2025),
                                    (date(2027, 2, 1), "2026-12", 2026), (date(2026, 3, 1), "2026-01", 2025)):
            self.assertEqual((periods.wapor_latest(today), periods.wapor_last_year(today)), (latest, year))

    @mock.patch("apps.analysis.data.periods.date")
    @mock.patch("apps.geoportal.raster.wapor_periods")
    def test_periods_outside_are_not_offered(self, listed, today):
        today.today.return_value = date(2026, 12, 22)
        listed.return_value = ["1998-01", "2018-01", "2026-10", "2026-11"]
        self.assertEqual(wapor.periods("L1-PCP-M"), ["2018-01", "2026-10"])
        listed.return_value = ["2026-10-D3", "2026-11-D1"]
        self.assertEqual(wapor.periods("L1-T-D"), ["2026-10-D3"])
        listed.return_value = ["1998", "2018", "2025", "2026"]
        self.assertEqual(wapor.periods("L1-PCP-A"), ["2018", "2025"])

    @mock.patch("apps.analysis.data.periods.date")
    def test_values_are_checked(self, today):
        today.today.return_value = date(2026, 12, 22)
        self.assertEqual(periods.clean("2020-05", SPEC, {"step": "M"}), ("2020-05", None))
        self.assertEqual(periods.clean("2020-05", SPEC, {"step": "A"}), ("2020", None))      # a month stands for its year
        self.assertEqual(periods.clean("2026-10", SPEC, {"step": "A"}), ("2025", None))      # 2026 isn't complete
        self.assertIn("between 2018-01 and 2026-10", periods.clean("2026-11", SPEC, {"step": "M"})[1])
        self.assertIn("choose a month", periods.clean("soon", SPEC, {"step": "M"})[1])
        shown = periods.public(SPEC)
        self.assertEqual((shown["first"], shown["last"], shown["last_year"], shown["default"]), ("2018-01", "2026-10", "2025", "2018-01"))

    @mock.patch("apps.analysis.data.periods.date")
    def test_yearly_sources(self, today):
        today.today.return_value = date(2027, 1, 20)
        self.assertEqual(periods.limits("modis"), ("2001", "2026"))            # January 2027 isn't published yet
        self.assertEqual(periods.limits("modis_aqua"), ("2003", "2024"))
        self.assertEqual(periods.limits("cci_lc"), ("1992", "2020"))
        spec = {"name": "year", "type": "period", "source": "modis_aqua", "yearly": True, "default": "latest", "label": "Year"}
        self.assertEqual(periods.clean("2010", spec, {}), ("2010", None))
        self.assertIn("between 2003 and 2024", periods.clean("2026", spec, {})[1])
        self.assertEqual(periods.public(spec)["default"], "2024")

    @mock.patch("apps.analysis.data.periods.date")
    def test_source_follows_another_parameter(self, today):
        today.today.return_value = date(2026, 12, 22)
        spec = {"name": "year", "type": "period", "source": "worldpop", "source_when": {"ghsl": {"data": ["g"]}}, "yearly": True, "default": "2025", "label": "Year"}
        self.assertEqual(periods.clean("2021", spec, {"data": "w"}), ("2021", None))
        self.assertIn("every 5 years", periods.clean("2021", spec, {"data": "g"})[1])
        self.assertEqual(periods.clean("1975", spec, {"data": "g"}), ("1975", None))
        self.assertIn("between 2015", periods.clean("1975", spec, {"data": "w"})[1])
        shown = periods.public(spec)
        self.assertEqual((len(shown["years"]), shown["years"][0]["label"]), (16, "2030 (projection)"))
        self.assertEqual([y["value"] for y in shown["other_years"][0]["years"]][:3], ["2030", "2025", "2020"])

    @mock.patch("apps.analysis.data.periods.date")
    def test_optional(self, today):
        today.today.return_value = date(2026, 12, 22)
        spec = {"name": "compare", "type": "period", "source": "wapor", "yearly": True, "optional": True, "default": "none", "label": "Compare"}
        for left_out in (None, "", 0, "0", "none"):
            self.assertEqual(periods.clean(left_out, spec, {}), ("none", None))
        self.assertEqual(periods.clean("2025", spec, {}), ("2025", None))
        self.assertIn("between 2018 and 2025", periods.clean("2026", spec, {})[1])
        self.assertEqual(periods.public(spec)["default"], "none")
