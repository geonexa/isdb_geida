"""The worldwide lists of airports, seaports and power plants: kept copy, bad downloads (network patched)."""
import io
import os
import tempfile
import time
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, override_settings

from apps.analysis.data import sites
from apps.analysis.data.base import DatasetUnavailable

GOOD = b"ident,type,name,latitude_deg,longitude_deg,iso_country,scheduled_service,iata_code\nA,large_airport,One,1.0,32.0,UG,yes,ONE\n"


class SitesTests(SimpleTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "sites" / "airports.csv"
        conf = override_settings(DATA_DIR=Path(tmp.name))
        conf.enable()
        self.addCleanup(conf.disable)

    def _open(self, body):
        return mock.patch("urllib.request.urlopen", side_effect=body if isinstance(body, Exception) else lambda *a, **k: io.BytesIO(body))

    def test_downloaded_once(self):
        with self._open(GOOD) as web:
            self.assertEqual(sites.airports()[0]["iata"], "ONE")
            sites.airports()
        self.assertEqual(web.call_count, 1)

    def test_an_old_copy_is_used_when_the_download_fails(self):
        with self._open(GOOD):
            sites.airports()
        old = time.time() - sites.MAX_AGE - 10
        for bad in (OSError("offline"), b"<html>sorry</html>"):
            os.utime(self.file, (old, old))
            log = []
            with self._open(bad):
                self.assertEqual(len(sites.airports(log=log.append)), 1)
            self.assertIn("no newer copy", log[0])
        self.assertEqual([p.name for p in self.file.parent.iterdir() if ".part" in p.name], [])

    def test_unavailable(self):
        with self._open(OSError("offline")), self.assertRaises(DatasetUnavailable):
            sites.airports()
