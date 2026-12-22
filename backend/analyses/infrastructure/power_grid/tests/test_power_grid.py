import json

from django.conf import settings

from apps.analysis.core.testing import AnalysisTestCase

# Area of the test project: 34.0 to 34.5 E, 2.0 to 2.5 N (0.1 degree is about 11.1 km).


def pt(lon, lat, **p):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": p}


def line(coords, **p):
    return {"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords}, "properties": p}


class Osm(AnalysisTestCase):
    def osm(self, layer, *features):
        """Serve features as an OpenStreetMap layer."""
        for i, f in enumerate(features):
            f["properties"].setdefault("osm_id", f"node/{i + 1}")
        path = self._tmp / f"{layer}.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": list(features)}))
        self.use_dataset(f"osm_{layer}", path)

    def sites(self, file, text):
        """Serve a worldwide list (apps.analysis.data.sites) from a file."""
        folder = settings.DATA_DIR / "sites"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file).write_text(text, encoding="latin-1")


WRI = """country,country_long,name,gppd_idnr,capacity_mw,latitude,longitude,primary_fuel
UGA,Uganda,Alpha,U1,40,2.21,34.2,Hydro
UGA,Uganda,Beta,U2,10,2.4,34.8,Solar
UGA,Uganda,Gamma Falls,U3,99,2.4,34.25,Hydro
UGA,Uganda,Far away,U4,10,9.0,34.8,Solar
"""


class PowerGridTests(Osm):
    analysis_id = "power_grid"

    def setUp(self):
        self.sites("power_plants.csv", WRI)
        self.osm("power_lines", line([[34.0, 2.25], [34.5, 2.25]], power="line", voltage="132000;33000"),
                 line([[34.1, 2.1], [34.1, 2.2]], power="minor_line"), line([[34.7, 2.1], [34.7, 2.2]], power="line", voltage="220"))
        self.osm("power_assets", pt(34.6, 2.25, name="East SS", power="substation", voltage="132000"),
                 pt(34.2, 2.2, power="plant", **{"plant:source": "hydro"}),
                 pt(34.3, 2.3, name="Gamma", power="plant", **{"plant:source": "hydro", "plant:output:electricity": "120 MW"}),
                 pt(34.3, 2.31, power="generator", **{"generator:source": "solar"}))
        self.osm("places", pt(34.2, 2.26, name="Near", place="village"), pt(34.3, 2.45, name="Off", place="village"))

    def test_lines_plants_and_reach(self):
        run = self.run_analysis()
        self.assertAlmostEqual(self.metric(run, "line_km"), 55.6 + 11.1, delta=0.3)
        self.assertEqual(self.metric(run, "nearest_high"), "In the area")
        self.assertAlmostEqual(self.metric(run, "nearest_substation"), 11.1, delta=0.1)
        by = {r["kind"]: r for r in self.table(run, "by_voltage")}
        self.assertAlmostEqual(by["60 to 199 kV"]["km_in"], 55.6, delta=0.2)
        self.assertEqual(by["200 kV and above"]["km_in"], 0)       # 220 typed in kV, outside the area
        plants = {r["name"]: r for r in self.table(run, "plants")}
        # Alpha fills in the plant mapped without a name; Gamma is known by its name; Beta comes from the list only.
        self.assertEqual({n: (r["mw"], r["from"]) for n, r in plants.items()},
                         {"Alpha": (40, "OpenStreetMap"), "Gamma": (120, "OpenStreetMap"), "Beta": (10, "WRI")})
        self.assertEqual(self.metric(run, "near_places"), 50)
        self.assertTrue(20 < self.metric(run, "near_area") < 35)
        self.assertEqual(sum(r["n"] for r in self.table(run, "settlements")), 2)

    def test_no_grid_in_the_area(self):
        self.osm("power_lines", line([[34.7, 2.1], [34.7, 2.2]], power="line"))
        run = self.run_analysis({"around_km": 0, "near_km": 1})
        self.assertAlmostEqual(self.metric(run, "nearest_line"), 22.2, delta=0.1)
        self.assertEqual(self.metric(run, "near_area"), 0)
        self.assertIn("No power line is mapped inside the area", run.summary)

    def test_reading_values(self):
        from analyses.infrastructure.power_grid.run import megawatts, volts
        self.assertEqual([megawatts(v) for v in ("42 MW", "100MW", "0.5 kW", "1.2 GW", "yes", None, "7,8 MW")],
                         [42, 100, 0.0005, 1200, None, None, 7.8])
        self.assertEqual(volts({"power": "line", "voltage": "220;110;20"}), 220_000)
        self.assertEqual(volts({"power": "minor_line", "voltage": "240"}), 240)
        self.assertIsNone(volts({"power": "line"}))
