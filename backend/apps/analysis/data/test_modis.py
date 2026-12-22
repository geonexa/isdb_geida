"""The MODIS file search: satellites are told apart by the file's name, and the newest version of a tile wins."""
from unittest import mock

from django.test import SimpleTestCase

from . import modis


def item(name, **props):
    return {"id": name, "properties": props, "assets": {"LST_Day_1km": {"href": f"https://x/{name}.tif"}}}


class ModisTests(SimpleTestCase):
    @mock.patch("apps.analysis.data.land._get_json")
    def test_items(self, get):
        get.return_value = {"features": [
            item("MYD11A2.A2024009.h20v05.061.2024018"), item("MYD11A2.A2024009.h20v05.061.2024030", platform="aqua"),
            item("MYD11A2.A2024345.h20v05.061.2024360"),                       # no platform, as many files of 2024
            item("MOD11A2.A2024009.h20v05.061.2024018", platform="terra"), item("MYD11A2.A2023361.h20v05.061.2024005")], "links": []}
        found = modis._items("lst_day", 2024, (30, 30, 31, 31))
        self.assertEqual(sorted(found), [(9, 20, 5), (345, 20, 5)])
        self.assertTrue(found[(9, 20, 5)][0].endswith("2024030"))
        self.assertNotIn("query", get.call_args.args[1])

    def test_grid(self):
        g = modis.grid("lst_day", (30.0, 30.0, 30.1, 30.1))
        self.assertAlmostEqual(g.transform.a, 926.625, delta=0.01)
        self.assertLess(g.shape[0], 18)
