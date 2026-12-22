"""
Soil properties: ISRIC SoilGrids 2.0 (Poggio et al. 2021), global at 250 m, read straight from ISRIC's file server.

Each map (a property, a depth and a statistic, e.g. clay_0-5cm_mean) is published as a few thousand cloud-optimised
GeoTIFF tiles listed in a VRT of about 6 MB. The list is read once per map and kept as a small tile index in
DATA_DIR/soilgrids/index/; a run then reads only the tiles under its area, as catalogue layers are read (data/cog.py).

    ds = get_dataset("soilgrids")
    r = ds.read("clay", "0-5", bbox, iso3)          # ops.grid.Raster in %, UTM, 250 m

Values are stored as whole numbers in mapped units; read() converts them (PROPERTIES gives the divisor and unit).
"""
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from django.conf import settings

from .base import DatasetUnavailable, cache_lock, part_path
from .cog import CatalogRaster

BASE = "https://files.isric.org/soilgrids/latest/data"
DEPTHS = {"0-5": 5, "5-15": 10, "15-30": 15, "30-60": 30, "60-100": 40, "100-200": 100}   # cm: thickness
# property -> (label, unit, stored value ÷ this, decimals)
PROPERTIES = {
    "clay": ("Clay", "%", 10, 1), "sand": ("Sand", "%", 10, 1), "silt": ("Silt", "%", 10, 1),
    "phh2o": ("pH (in water)", "", 10, 1), "soc": ("Organic carbon", "g/kg", 10, 1),
    "nitrogen": ("Total nitrogen", "g/kg", 100, 2), "cec": ("Nutrient-holding capacity (CEC)", "cmol/kg", 10, 1),
    "cfvo": ("Stones (over 2 mm)", "% of volume", 10, 1), "bdod": ("Bulk density", "g/cm³", 100, 2),
    "ocs": ("Carbon stock, 0–30 cm", "t/ha", 1, 0),
}
TILE = re.compile(r"<SourceFilename[^>]*>([^<]+)</SourceFilename>.*?<DstRect xOff=\"([\d.]+)\" yOff=\"([\d.]+)\" "
                  r"xSize=\"([\d.]+)\" ySize=\"([\d.]+)\"", re.S)


def parse_vrt(text):
    """{"tiles": [[name, x0, y0, x1, y1], …]} of a SoilGrids VRT, in projected metres."""
    x0, res, _, y0, _, dy = (float(v) for v in re.search(r"<GeoTransform>([^<]+)<", text)[1].split(","))
    tiles = [[name.removeprefix("./"), x0 + float(c) * res, y0 + (float(r) + float(h)) * dy, x0 + (float(c) + float(w)) * res, y0 + float(r) * dy]
             for name, c, r, w, h in TILE.findall(text)]
    if not tiles:
        raise ValueError("no tiles in the VRT")
    return {"tiles": tiles}


class SoilGrids(CatalogRaster):
    def __init__(self):
        super().__init__({
            "id": "soilgrids", "name": "SoilGrids 2.0", "source": "ISRIC", "res": "250 m", "scale": 250, "period": "2020",
            "cog": {"nodata": -32768}, "legend": {"type": "ramp"}, "licence": "CC BY 4.0",
            "attribution": "SoilGrids 2.0, ISRIC – World Soil Information (Poggio et al. 2021, SOIL 7, 217–240), CC BY 4.0"})

    def pick_period(self, year):
        return year                                   # the "period" of a clip is the map: clay_0-5cm_mean

    def local_files(self, iso3, year=None):
        """Only a file for exactly this map: <ISO3>_clay_0-5cm_mean.tif."""
        p = self.local_dir / f"{iso3.upper()}_{year}.tif"
        return [p] if p.exists() else []

    def index(self, name):
        """The tiles of a map, from its VRT (read once, then kept)."""
        path = Path(settings.DATA_DIR) / self.id / "index" / f"{name}.json"
        with cache_lock(path):
            if path.exists():
                return json.loads(path.read_text())["tiles"]
            url = f"{BASE}/{name.split('_')[0]}/{name}.vrt"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "GEIDA"})
                with urllib.request.urlopen(req, timeout=90) as resp:  # noqa: S310 (fixed public server)
                    idx = parse_vrt(resp.read().decode("utf-8"))
            except (urllib.error.URLError, OSError, ValueError, TypeError) as exc:
                raise DatasetUnavailable(f"SoilGrids can't be reached at the moment ({exc}). Try again later.") from None
            part = part_path(path)
            part.write_text(json.dumps(idx))
            part.replace(path)
            return idx["tiles"]

    def source_files(self, year, bbox):
        x0, y0, x1, y1 = _homolosine_bounds(bbox)
        folder = f"{BASE}/{year.split('_')[0]}"
        found = [f"{folder}/{n}" for n, a, b, c, d in self.index(year) if a < x1 and c > x0 and b < y1 and d > y0]
        if not found:
            raise DatasetUnavailable("SoilGrids has no data over the area.")
        return found

    def read(self, prop, depth, bbox, iso3, stat="mean", log=lambda msg: None):
        """A map over bbox (lon/lat) as a Raster in readable units. Safe to call from several threads."""
        from ..ops import grid as G
        from .cog import _bbox_polygon
        path, _ = self.clip(_bbox_polygon(bbox), iso3, f"{prop}_{depth}cm_{stat}", log=log)
        r = G.read(path)
        return r.like(r.data / PROPERTIES[prop][2])


def _homolosine_bounds(bbox, n=20):
    """Bounds in SoilGrids' projection (interrupted Goode homolosine) of a lon/lat box, with a pixel or two around it."""
    from osgeo import osr
    osr.UseExceptions()
    src, dst = osr.SpatialReference(), osr.SpatialReference()
    src.ImportFromEPSG(4326)
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst.ImportFromProj4("+proj=igh +lon_0=0 +datum=WGS84 +units=m +no_defs")
    tr = osr.CoordinateTransformation(src, dst)
    w, s, e, north = bbox
    pts = [tr.TransformPoint(w + (e - w) * i / n, s + (north - s) * j / n)[:2] for i in range(n + 1) for j in range(n + 1)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs) - 500, min(ys) - 500, max(xs) + 500, max(ys) + 500


def soil_datasets():
    return [SoilGrids()]
