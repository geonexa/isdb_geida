"""Made-up shaking (0.3 g in the west, 0.05 g in the east) and three earthquakes."""
from unittest import mock

import numpy as np
from affine import Affine

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data import quakes
from apps.analysis.data.base import DatasetUnavailable
from apps.analysis.ops import grid as G


def shaking(bbox):
    lon = 33.5 + (np.arange(40) + 0.5) * 0.05
    return G.Raster(np.tile(np.where(lon < 34.1, 0.3, 0.05), (40, 1)).astype("float32"), Affine(0.05, 0, 33.5, 0, -0.05, 3.0), "EPSG:4326", {})


def events(bbox, since, least, log=print):
    row = lambda lon, mag, date: {"lon": lon, "lat": 2.1, "mag": mag, "depth": 10.0, "date": date, "name": "Somewhere", "id": f"us{lon}"}  # noqa: E731
    return [row(34.7, 7.1, "1990-05-20"), row(34.1, 5.4, "2001-01-02"), row(36.6, 6.2, "2010-03-04")]     # 55 km away, inside, 267 km away


def down(*args, **kw):
    raise DatasetUnavailable("It didn't answer.")


@mock.patch.object(quakes, "shaking", shaking)
@mock.patch.object(quakes, "events", events)
class EarthquakeTests(AnalysisTestCase):
    analysis_id = "earthquake"
    area_bbox = (34.0, 2.0, 34.2, 2.2)

    def setUp(self):
        self.synthetic_dataset("worldpop", lambda lon, lat: np.full_like(lon, 2.0), year=2025)

    def test_shaking_and_events(self):
        run = self.run_analysis({"around_km": 100})
        self.assertEqual(self.metric(run, "count"), 2)                      # the third is too far
        self.assertEqual(self.metric(run, "largest"), "7.1")
        self.assertIn("to the east", self.output(run, "largest")["note"])
        self.assertAlmostEqual(self.table(run, "events")[0]["away"], 55.6, delta=0.5)
        classes = {r["hazard"]: r for r in self.table(run, "classes")}
        self.assertGreater(classes["High"]["share"], 25)
        self.assertGreater(classes["Low"]["share"], 25)
        self.assertAlmostEqual(sum(r["share"] for r in classes.values()), 100, delta=0.3)
        self.assertEqual(self.metric(run, "people_high"), classes["High"]["people"])
        self.assertIn("1 of them of magnitude 6 or more", run.summary)

    def test_one_source_is_enough(self):
        with mock.patch.object(quakes, "shaking", down):
            run = self.run_analysis({"around_km": 0})
        self.assertEqual(self.metric(run, "count"), 1)
        self.assertIn("Not available", run.summary)
        with mock.patch.object(quakes, "events", down):
            self.assertEqual(self.run_analysis().status, "done")
            with mock.patch.object(quakes, "shaking", down):
                self.run_analysis(expect="failed")
