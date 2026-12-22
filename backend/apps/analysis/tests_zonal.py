"""ops/zonal.py against values worked out by hand."""
import tempfile
from pathlib import Path

import numpy as np
import rasterio
import shapely
from django.test import SimpleTestCase
from rasterio.transform import from_origin

from apps.analysis.ops import zonal


class ZonalTests(SimpleTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def tif(self, data, crs="EPSG:32636", origin=(500000, 100), cell=10, nodata=None, transform=None, **kw):
        data = np.asarray(data)
        data = data[None] if data.ndim == 2 else data
        p = Path(self.tmp.name) / f"r{len(list(Path(self.tmp.name).iterdir()))}.tif"
        with rasterio.open(p, "w", driver="GTiff", count=data.shape[0], height=data.shape[1], width=data.shape[2],
                           dtype=data.dtype, crs=crs, transform=transform or from_origin(*origin, cell, cell), nodata=nodata) as d:
            d.write(data)
            if kw.get("scale"):
                d.scales, d.offsets = [kw["scale"]] * data.shape[0], [kw.get("offset", 0)] * data.shape[0]
        return p

    def stats(self, path, geoms, crs="EPSG:32636", **kw):
        with zonal.opened(path) as src:
            return zonal.statistics(src, geoms, crs, **kw)[1]

    def test_edge_cells_count_by_share_and_nodata_is_left_out(self):
        p = self.tif(np.array([[1, 2], [3, -9]], "float32"), nodata=-9)
        box = shapely.box(500000, 90, 500015, 100)          # cell 1 whole, half of cell 2
        r = self.stats(p, [box, shapely.box(500000, 80, 500020, 100)])
        self.assertAlmostEqual(r[0]["mean"], (1 + 0.5 * 2) / 1.5, 6)
        self.assertAlmostEqual(r[0]["sum"], 2.0, 6)
        self.assertAlmostEqual(r[0]["count"], 1.5, 6)
        self.assertAlmostEqual(r[1]["mean"], 2.0, 6)
        self.assertAlmostEqual(r[1]["count"], 3, 6)
        self.assertEqual((r[1]["min"], r[1]["max"]), (1, 3))

    def test_polygon_smaller_than_a_cell_outside_and_not_a_number(self):
        p = self.tif(np.array([[7, np.nan]], "float32"))
        r = self.stats(p, [shapely.box(500002, 92, 500004, 94), shapely.box(500012, 92, 500014, 94), shapely.box(0, 0, 1, 1)])
        self.assertAlmostEqual(r[0]["mean"], 7)
        self.assertAlmostEqual(r[0]["count"], 0.04, 6)
        for x in r[1:]:
            self.assertEqual((x["count"], x["mean"], x["sum"]), (0, None, None))
        with zonal.opened(p) as src:
            self.assertEqual(zonal.coverage(src, [shapely.box(0, 0, 1, 1), shapely.box(499990, 90, 500010, 100),
                                                  shapely.box(500000, 90, 500010, 100)], "EPSG:32636"), (1, 1))

    def test_bands_percentiles_scale(self):
        p = self.tif(np.stack([np.arange(100).reshape(10, 10), np.full((10, 10), 5)]).astype("int16"), scale=0.1, offset=1)
        box = shapely.box(500000, 0, 500100, 100)
        r = self.stats(p, [box], stats=["mean", "median"], percentiles=[90], bands=[1, 2])[0]
        self.assertAlmostEqual(r["b1_mean"], 4.95 + 1, 5)
        self.assertAlmostEqual(r["b1_median"], 4.95 + 1, 1)
        self.assertAlmostEqual(r["b1_p_90"], 8.95 + 1, 0)
        self.assertAlmostEqual(r["b2_mean"], 1.5, 5)
        with self.assertRaisesMessage(zonal.ZonalError, "band 3"):
            self.stats(p, [box], bands=[3])

    def test_nodata_the_cell_type_cannot_hold(self):
        p = self.tif(np.full((2, 2), 4, "uint8"))
        with zonal.opened(p) as src:
            source = zonal._source(src, 1)
            source.ds = type("D", (), {"nodatavals": (-9999.0,), "dtypes": ("uint8",)})()
            self.assertIsNone(source.nodata_value())

    def test_south_up_raster(self):
        a = np.array([[1, 1], [9, 9]], "float32")            # first row is the southern one
        p = self.tif(a, transform=rasterio.Affine(10, 0, 500000, 0, 10, 80))
        self.assertAlmostEqual(self.stats(p, [shapely.box(500000, 80, 500020, 90)])[0]["mean"], 1)

    def test_lonlat_means_are_weighted_by_true_area_but_sums_are_not(self):
        # One row at the equator, one at 60° N (half the area): a two-row raster of 60° cells.
        a = np.array([[2], [1]], "float64")
        p = self.tif(a, crs="EPSG:4326", transform=from_origin(0, 61, 1, 30.5))
        r = self.stats(p, [shapely.box(0, 0, 1, 61)], crs="EPSG:4326")[0]
        w = [np.sin(np.radians(61)) - np.sin(np.radians(30.5)), np.sin(np.radians(30.5))]
        self.assertAlmostEqual(r["mean"], (2 * w[0] + w[1]) / sum(w), 2)
        self.assertAlmostEqual(r["sum"], 3)

    def test_class_areas(self):
        a = np.array([[1, 1], [2, 0]], "uint8")
        p = self.tif(a, cell=1000, origin=(500000, 10000), nodata=0)
        with zonal.opened(p) as src:
            cols, rows = zonal.class_areas(src, [shapely.box(500000, 8000, 502000, 10000), None], "EPSG:32636", {1: "Trees"})
        self.assertEqual(rows[0]["main_class"], "Trees")
        self.assertAlmostEqual(rows[0]["trees_pct"], 200 / 3, 3)
        self.assertAlmostEqual(rows[0]["trees_km2"], 2.0, 2)       # UTM scale 0.9996: 0.08% off
        self.assertAlmostEqual(rows[0]["class_2_km2"], 1.0, 2)
        self.assertIsNone(rows[1]["main_class"])
        self.assertEqual([c["key"] for c in cols][:3], ["main_class", "trees_km2", "trees_pct"])

    def test_class_area_is_true_on_lonlat_and_web_mercator(self):
        # The same 0.2° box at 40° N, three ways: about 22.2 km x 17.1 km.
        box = shapely.box(60, 40, 60.2, 40.2)
        true = zonal._transform([box], "EPSG:4326", "EPSG:6933")[0].area / 1e6
        ll = self.tif(np.ones((40, 40), "uint8"), crs="EPSG:4326", transform=from_origin(59.95, 40.25, 0.0075, 0.0075))
        from rasterio.warp import transform_bounds
        w, s, e, n = transform_bounds("EPSG:4326", "EPSG:3857", 59.9, 39.9, 60.3, 40.3)
        wm = self.tif(np.ones((300, 300), "uint8"), crs="EPSG:3857", transform=from_origin(w, n, (e - w) / 300, (n - s) / 300))
        for p in (ll, wm):
            with zonal.opened(p) as src:
                row = zonal.class_areas(src, [box], "EPSG:4326")[1][0]
            self.assertAlmostEqual(row["class_1_km2"] / true, 1, 3)

    def test_too_many_classes_and_no_polygons(self):
        p = self.tif(np.arange(400).reshape(20, 20).astype("int32"))
        with zonal.opened(p) as src:
            with self.assertRaisesMessage(zonal.ZonalError, "doesn't look like classes"):
                zonal.class_areas(src, [shapely.box(500000, -100, 500200, 100)], "EPSG:32636")
            with self.assertRaisesMessage(zonal.ZonalError, "no polygons"):
                zonal.statistics(src, [shapely.Point(1, 1)], "EPSG:32636")

    def test_invalid_polygon_and_blocks(self):
        a = np.random.default_rng(1).random((600, 600)).astype("float32")
        p = self.tif(a, origin=(500000, 6000))
        bow = shapely.Polygon([(500000, 0), (506000, 6000), (506000, 0), (500000, 6000)])
        self.assertAlmostEqual(self.stats(p, [bow])[0]["count"], 180000, 0)
        whole, old = shapely.box(500000, 0, 506000, 6000), zonal.MAX_CELLS
        try:
            zonal.MAX_CELLS = 5000
            r = self.stats(p, [whole])[0]
        finally:
            zonal.MAX_CELLS = old
        self.assertAlmostEqual(r["sum"], float(a.astype("float64").sum()), 1)
        self.assertAlmostEqual(r["std"], float(a.std()), 4)
