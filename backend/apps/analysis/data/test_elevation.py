"""The 90 m elevation tiles that fill the gap in the public 30 m model."""
from unittest import mock

from django.test import SimpleTestCase

from . import elevation
from .registry import get_dataset


class TestElevationGap(SimpleTestCase):
    def test_tiles_under_an_area(self):
        self.assertEqual(elevation.missing_tiles((47.8, 40.5, 48.2, 40.8)), [(40, 47), (40, 48)])
        self.assertEqual(elevation.missing_tiles((47.0, 40.0, 48.0, 41.0)), [(40, 47)])      # edges only touch the others
        self.assertEqual(elevation.missing_tiles((32.0, 1.0, 33.0, 2.0)), [])

    def test_30_m_lies_on_top(self):
        ds = get_dataset("elevation")
        with mock.patch("apps.analysis.data.cog.CatalogRaster.source_files", return_value=["glo30.tif"]):
            files = ds.source_files(None, (42.8, 41.6, 43.3, 42.0))
        self.assertEqual(files[-1], "glo30.tif")
        self.assertTrue(files[0].endswith("Copernicus_DSM_COG_30_N41_00_E043_00_DEM.tif"))

    def test_the_reader_is_told(self):
        ds = get_dataset("elevation")
        with mock.patch.object(ds, "local_files", return_value=[]):
            self.assertIn("90 m", ds.coarse_note((47.8, 40.5, 48.2, 40.8), "AZE"))
            self.assertEqual(ds.coarse_note((32, 1, 33, 2), "UGA"), "")
