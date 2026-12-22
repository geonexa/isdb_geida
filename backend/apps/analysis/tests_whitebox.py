"""WhiteboxTools runs at the same time without disturbing each other."""
import gc
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
from django.test import SimpleTestCase, override_settings
from rasterio.transform import from_origin

from .engines import whitebox
from .ops import grid as G
from .ops import hydro


@unittest.skipUnless(whitebox.available(), "WhiteboxTools is not installed")
class SimultaneousRunsTests(SimpleTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="geida-whitebox-test-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        z = np.add.outer(np.arange(40.0), np.arange(40.0)).astype("float32")
        self.dem = G.Raster(z, from_origin(500000, 200000, 30, 30), "EPSG:32636")

    def test_each_instance_has_its_own_executable(self):
        a, b = whitebox.tools(self.tmp), whitebox.tools(self.tmp)
        own = Path(a.exe_path)
        self.assertNotEqual(a.exe_path, b.exe_path)
        self.assertTrue((own / a.exe_name).exists())
        del a
        gc.collect()
        self.assertFalse(own.exists())
        self.assertEqual(list(self.tmp.iterdir()), [])   # nothing left in the run's (or the cache's) folder

    def test_same_dem_at_the_same_time(self):
        ctx = SimpleNamespace(log=lambda *a: None)
        with override_settings(DATA_DIR=self.tmp), mock.patch.object(hydro.cache, "path_for", return_value=self.tmp / "flow"):
            with ThreadPoolExecutor(4) as pool:
                flows = list(pool.map(lambda _: hydro.flow(ctx, self.dem).accumulation().data, range(12)))
        for acc in flows:
            np.testing.assert_array_equal(acc, flows[0])
        self.assertEqual(sorted(p.name for p in (self.tmp / "flow").iterdir()), ["acc.tif", "dem.tif", "dir.tif", "filled.tif"])
