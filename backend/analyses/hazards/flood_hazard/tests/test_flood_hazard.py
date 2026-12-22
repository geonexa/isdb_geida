"""A made-up river: permanent water in a strip, floods wider with the return period."""
import json
import tempfile
from pathlib import Path
from unittest import mock

import numpy as np
from affine import Affine
from django.test import SimpleTestCase
from rasterio.errors import RasterioIOError

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data import flood, people
from apps.analysis.data.base import DatasetUnavailable

MID, KM = 34.1, 1 / 111.2


def fake(what, bbox):
    w, s, e, n = bbox
    res = flood.RES
    lon = w + (np.arange(int((e - w) / res) + 1) + 0.5) * res
    away = np.abs(lon - MID) / KM
    half = 0.5 if what == flood.WATER else {10: 1, 20: 1.5, 50: 2, 75: 2, 100: 3, 200: 3, 500: 4}[what]
    row = np.where(away <= half, 1.0 if what == flood.WATER else np.where(away < 2, 3.0, 0.4), np.nan)
    return np.tile(row, (int((n - s) / res) + 1, 1)).astype("float32"), Affine(res, 0, w, 0, -res, n)


@mock.patch.object(flood, "tiles", lambda bbox: ["ID1"])
class FloodHazardTests(AnalysisTestCase):
    analysis_id = "flood_hazard"
    area_bbox = (34.0, 2.0, 34.2, 2.2)          # 22.2 x 22.1 km

    def setUp(self):
        self.synthetic_dataset("worldpop", lambda lon, lat: np.full_like(lon, 2.0), year=2025)
        self.synthetic_dataset("landcover", lambda lon, lat: np.where(lon > MID + 10 * KM, 80.0, np.where(lat > 2.1, 40.0, 30.0)))
        self.osm("osm_roads", [{"type": "LineString", "coordinates": [[33.95, 2.05], [34.25, 2.05]]}])
        pts = [[MID + 1 * KM, 2.1], [MID + 8 * KM, 2.1], [34.3, 2.1]]     # flooded, dry, outside
        self.osm("osm_schools", [{"type": "Point", "coordinates": c} for c in pts])
        self.osm("osm_health", [])

    def osm(self, name, geoms):
        path = self._tmp / f"{name}.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": g, "properties": {"name": f"N{i}"}} for i, g in enumerate(geoms)]}))
        self.use_dataset(name, path)

    @mock.patch.object(flood, "read", fake)
    def test_100_year_flood(self):
        run = self.run_analysis()
        self.assertAlmostEqual(self.metric(run, "flooded_km2"), 5 * 22.1, delta=4)       # 6 km wide less 1 km of river
        self.assertAlmostEqual(self.metric(run, "frequent_km2"), 1 * 22.1, delta=2.5)
        self.assertAlmostEqual(self.metric(run, "mean_depth"), (3 * 3 + 0.4 * 2) / 5, delta=0.15)
        rows = {r["what"]: r for r in self.table(run, "exposed")}
        self.assertAlmostEqual(rows["People"]["share"], 100 * 5 / 20.1, delta=1)
        self.assertAlmostEqual(rows["Cropland"]["share"], 100 * 5 / 20.1, delta=1)
        self.assertAlmostEqual(rows["Roads"]["total"], 22.2, delta=0.3)
        self.assertAlmostEqual(rows["Roads"]["flooded"], 5, delta=0.4)
        self.assertEqual((rows["Schools"]["total"], rows["Schools"]["flooded"]), (2, 1))
        areas = [r["km2"] for r in self.table(run, "periods")]
        self.assertEqual(areas, sorted(areas))
        self.assertAlmostEqual(sum(r["km2"] for r in self.table(run, "depths")), self.metric(run, "flooded_km2"), delta=0.3)
        self.assertIn("1% chance in any year", run.summary)

    def test_a_lake_shore_is_not_flooded_land(self):
        self.synthetic_dataset("landcover", lambda lon, lat: np.where(np.abs(lon - MID) < 6 * KM, 80.0, 30.0))      # a lake wider than JRC's water
        with mock.patch.object(flood, "read", fake):
            self.assertEqual(self.metric(self.run_analysis(), "flooded_km2"), 0)

    @mock.patch.object(flood, "read", lambda what, bbox: (np.full_like(fake(what, bbox)[0], np.nan), fake(what, bbox)[1]))
    def test_no_river_flooding(self):
        run = self.run_analysis()
        self.assertEqual(self.metric(run, "flooded_km2"), 0)
        self.assertIn("No river flooding is mapped", run.summary)

    @mock.patch.object(flood, "read", side_effect=DatasetUnavailable("JRC's flood maps couldn't be read."))
    def test_service_down(self, _):
        self.assertIn("couldn't be read", self.run_analysis(expect="failed").error)


class FloodTilesTest(SimpleTestCase):
    def test_tiles_over_an_area(self):
        self.assertEqual(flood.tiles((91.2, 24.4, 92.0, 25.0)), ["ID200_N30_E90"])
        self.assertEqual(len(flood.tiles((29.9, 9.9, 30.1, 10.1))), 4)

    def test_the_copy_is_read_when_jrc_is_closed(self):
        opened = []

        def fake_open(url):
            opened.append(url)
            if flood.BASE in url:
                raise RasterioIOError("closed")
            return "tile"
        with mock.patch("rasterio.open", fake_open), self.assertLogs(flood.log, "WARNING"):
            self.assertEqual(flood._open(100, "ID200_N30_E90"), "tile")
        self.assertEqual(opened[1], f"/vsicurl/{flood.COPY}/depth-rp100/ID200_N30_E90/ID200_N30_E90_RP100_depth.tif")


class NoticePageTest(SimpleTestCase):
    def test_a_web_page_is_not_saved_as_data(self):
        page = mock.MagicMock()
        page.__enter__.return_value.headers.get_content_type.return_value = "text/html"
        with tempfile.TemporaryDirectory() as d, mock.patch("urllib.request.urlopen", return_value=page):
            with self.assertRaises(DatasetUnavailable):
                people._download("https://example.test/a.zip", Path(d) / "a.zip", print)
            self.assertEqual(list(Path(d).iterdir()), [])
