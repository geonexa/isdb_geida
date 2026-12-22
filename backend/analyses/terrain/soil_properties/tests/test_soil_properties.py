"""Tests for soil properties on synthetic SoilGrids maps with known values."""
import itertools

import numpy as np

from apps.analysis.core.testing import AnalysisTestCase
from apps.analysis.data.soil import DEPTHS, PROPERTIES, SoilGrids, parse_vrt
from apps.analysis.ops import soil

# Stored (mapped) values: clay, sand, silt 20/40/40 %; pH 6.0; carbon 10 g/kg; nitrogen 1.5; CEC 15; stones 5 %; density 1.4
STORED = {"clay": 200, "sand": 400, "silt": 400, "phh2o": 60, "soc": 100, "nitrogen": 150, "cec": 150, "cfvo": 50, "bdod": 140}


class TestSoilProperties(AnalysisTestCase):
    analysis_id = "soil_properties"

    def soil(self, **changes):
        """Uniform soil; changes: {property: value or func(lon, lat)} or {(property, depth): value}."""
        def put(name, v):
            self.synthetic_dataset("soilgrids", lambda lon, lat: v(lon, lat) if callable(v) else np.full(lon.shape, v), size=80, year=name)
        for p, d in itertools.product(STORED, DEPTHS):
            put(f"{p}_{d}cm_mean", changes.get((p, d), changes.get(p, STORED[p])))
        for p, d in itertools.product(("phh2o", "soc", "clay"), DEPTHS):
            put(f"{p}_{d}cm_Q0.05", STORED[p] * 0.5)
            put(f"{p}_{d}cm_Q0.95", STORED[p] * 2)
        put("ocs_0-30cm_mean", changes.get("ocs", 45))

    def test_uniform_soil(self):
        self.soil()
        run = self.run_analysis()
        self.assertEqual(self.metric(run, "texture"), "Loam")
        self.assertEqual((self.metric(run, "ph"), self.metric(run, "organic_carbon"), self.metric(run, "carbon_stock")), (6.0, 10.0, 45))
        depth = {r["property"]: r["d0_5"] for r in self.table(run, "by_depth")}
        self.assertEqual((depth["Total nitrogen"], depth["Bulk density"], depth["Stones (over 2 mm)"]), (1.5, 1.4, 5.0))
        sure = next(r for r in self.table(run, "certainty") if r["property"] == "Organic carbon")
        self.assertEqual((sure["low"], sure["mean"], sure["high"]), (5.0, 10.0, 20.0))
        self.assertEqual(sum(r["share"] for r in self.table(run, "ph_classes")), 100)
        self.assertNotIn("no soil data", run.summary)
        self.assertEqual([d["id"] for d in run.datasets], ["soilgrids"])

    def test_depths_are_weighted_by_thickness(self):
        # 40, 20 and 10 g/kg over 5, 10 and 15 cm: (200 + 200 + 150) / 30
        self.soil()
        for d, v in (("0-5", 400), ("5-15", 200), ("15-30", 100)):
            self.synthetic_dataset("soilgrids", lambda lon, lat, v=v: np.full(lon.shape, v), size=80, year=f"soc_{d}cm_mean")
        self.assertAlmostEqual(self.metric(self.run_analysis(), "organic_carbon"), 550 / 30, delta=0.05)
        self.assertEqual(self.metric(self.run_analysis({"depth": "subsoil"}), "organic_carbon"), 10)

    def test_two_soils_and_a_gap(self):
        # West clay, east sand; no data north of 2.375 (a quarter of the area)
        gap = lambda v: (lambda lon, lat: np.where(lat > 2.375, -32768, v(lon)))                       # noqa: E731
        self.soil(clay=gap(lambda x: np.where(x < 34.25, 600, 30)), sand=gap(lambda x: np.where(x < 34.25, 200, 920)),
                  silt=gap(lambda x: np.where(x < 34.25, 200, 50)))
        run = self.run_analysis({"extra_map": "clay"})
        shares = {r["label"]: r["share"] for r in self.table(run, "texture_classes")}
        self.assertAlmostEqual(shares["Clay"], 50, delta=2)
        self.assertAlmostEqual(shares["Sand"], 50, delta=2)
        self.assertRegex(run.summary, "no soil data for 2[56]% of the area")
        self.assertEqual(self.output(run, "extra")["unit"], "%")

    def test_no_data_at_all(self):
        self.soil(clay=-32768)
        run = self.run_analysis(expect="failed")
        self.assertIn("no soil data inside the area", run.error)


class TestSmallSite(TestSoilProperties):
    """A 100 m site, smaller than a pixel: its area must still be right."""
    area_bbox = (34.2001, 2.2001, 34.2010, 2.2010)

    def test_two_soils_and_a_gap(self):
        self.soil()
        run = self.run_analysis()
        self.assertAlmostEqual(self.table(run, "texture_classes")[0]["area_km2"], 0.01, delta=0.002)
        self.assertIn("small next to", run.summary)
        self.assertGreater(self.output(run, "texture_map")["stats"]["count"], 0)


class TestSoilHelpers(AnalysisTestCase):
    analysis_id = "soil_properties"

    def test_texture_triangle(self):
        for (sa, si, cl), want in {(92, 5, 3): "Sand", (82, 12, 6): "Loamy sand", (65, 25, 10): "Sandy loam", (40, 40, 20): "Loam",
                                   (20, 65, 15): "Silt loam", (6, 88, 6): "Silt", (60, 13, 27): "Sandy clay loam", (32, 34, 34): "Clay loam",
                                   (10, 56, 34): "Silty clay loam", (52, 6, 42): "Sandy clay", (6, 47, 47): "Silty clay", (20, 20, 60): "Clay",
                                   (48, 45, 7): "Loam", (50, 45, 5): "Sandy loam"}.items():
            got = soil.texture(*(np.array([float(v)]) for v in (sa, si, cl)))[0]
            self.assertEqual(soil.TEXTURES[int(got)][0], want, (sa, si, cl))
        self.assertTrue(np.isnan(soil.texture(np.array([np.nan]), np.array([1.0]), np.array([1.0]))[0]))

    def test_tile_index(self):
        vrt = """<VRTDataset><GeoTransform> -1000, 250, 0, 5000, 0, -250</GeoTransform><VRTRasterBand>
          <ComplexSource><SourceFilename relativeToVRT="1">./clay_0-5cm_mean/a/a_1-1.tif</SourceFilename><SrcRect/>
          <DstRect xOff="4" yOff="8" xSize="2" ySize="4" /></ComplexSource></VRTRasterBand></VRTDataset>"""
        self.assertEqual(parse_vrt(vrt)["tiles"], [["clay_0-5cm_mean/a/a_1-1.tif", 0.0, 2000.0, 500.0, 3000.0]])
        self.assertEqual(SoilGrids().local_files("UGA", "clay_0-5cm_mean"), [])
        self.assertIn("ocs", PROPERTIES)
