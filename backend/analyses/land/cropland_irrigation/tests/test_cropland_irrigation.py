"""Cropland on made-up maps: rainfed land in both years, some becomes irrigated, some is new and some is lost."""
from unittest import mock

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data import cci
from apps.analysis.data.base import DatasetUnavailable


def fake_read(year, bbox, urls):
    a = np.full(cci.grid(bbox).shape, 130, "uint8")          # grassland
    a[10:20, 10:20] = 10                                     # 100 pixels rainfed in all years
    a[10:20, 20:24] = 20 if year >= 2010 else 10             # 40 become irrigated
    a[20:22, 10:20] = 30 if year >= 2015 else 40             # 20 become mostly cropland
    a[25:26, 10:20] = 11 if year < 2005 else 190             # 10 lost to a town
    return a


@mock.patch("apps.analysis.data.cci.files", lambda bbox: {y: ["x"] for y in range(1992, 2021)})
@mock.patch("apps.analysis.data.cci.read", fake_read)
class CroplandTests(AnalysisTestCase):
    analysis_id = "cropland_irrigation"
    area_bbox = (34.0, 2.0, 34.1, 2.1)
    KM2 = (111.195 / 360) ** 2 * np.cos(np.radians(2.05))

    def test_areas_and_change(self):
        run = self.run_analysis({"start": "2000", "end": "2020"})
        self.assertAlmostEqual(self.metric(run, "cropland"), 160 * self.KM2, delta=0.15)
        self.assertAlmostEqual(self.metric(run, "irrigated"), 40 * self.KM2, delta=0.05)
        rows = {r["year"]: r for r in self.table(run, "values")}
        self.assertEqual(len(rows), 21)
        self.assertAlmostEqual(rows[2000]["total"], 150 * self.KM2, delta=0.15)
        self.assertEqual(rows[2009]["irrigated"], 0)
        labels = [i["label"] for i in self.output(run, "change_map")["legend"]]
        self.assertEqual(labels, ["Cropland in both years", "New cropland", "No longer cropland", "Newly irrigated"])

    def test_one_year_has_no_change(self):
        run = self.run_analysis({"start": "2020", "end": "2020"})
        names = [o["name"] for o in run.outputs]
        self.assertNotIn("change_map", names)
        self.assertNotIn("series", names)

    def test_service_down(self):
        with mock.patch("apps.analysis.data.cci.files", side_effect=DatasetUnavailable("Try again in a few minutes.")):
            run = self.run_analysis(expect="failed")
        self.assertIn("Try again", run.error)
