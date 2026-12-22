"""
Elevation (Copernicus DEM GLO-30) as an analysis dataset, complete over land.

The public 30 m model leaves out 25 one-degree tiles over Azerbaijan, Armenia and their edges with Iran, Türkiye and
Georgia; the 90 m version of the same model has them. Areas touching those tiles are read from both, 90 m only where
30 m is missing, and results say so (coarse_note).
"""
from .cog import CatalogRaster

GLO90 = "https://copernicus-dem-90m.s3.amazonaws.com"
# South-west corners of the tiles in the 90 m tile list but not in the 30 m one (tileList.txt of both, December 2026)
MISSING = {(38, 45), (38, 46), (38, 48), (38, 49), (39, 44), (39, 45), (39, 46), (39, 47), (39, 48), (39, 49), (40, 43), (40, 44), (40, 45),
           (40, 46), (40, 47), (40, 48), (40, 49), (40, 50), (41, 43), (41, 44), (41, 45), (41, 46), (41, 47), (41, 48), (41, 49)}
NOTE = "The 30 m elevation data isn't published for Azerbaijan, Armenia and their borders: the 90 m version is used there, which smooths small features."


def missing_tiles(bbox):
    """The tiles under a lon/lat box that only the 90 m version has."""
    w, s, e, n = bbox
    return sorted((lat, lon) for lat, lon in MISSING if lon < e and lon + 1 > w and lat < n and lat + 1 > s)


class Elevation(CatalogRaster):
    def coarse_note(self, bbox, iso3):
        """What to tell the reader when part of bbox comes from the 90 m version, else ""."""
        return NOTE if missing_tiles(bbox) and not self.local_files(iso3) else ""

    def cache_path(self, bbox, iso3, suffix):
        # Clips made before the 90 m tiles were added have a hole there
        return super().cache_path(bbox, iso3, f"_with90m{suffix}" if missing_tiles(bbox) else suffix)

    def source_files(self, year, bbox):
        coarse = []
        for lat, lon in missing_tiles(bbox):
            name = f"Copernicus_DSM_COG_30_N{lat:02d}_00_E{lon:03d}_00_DEM"
            coarse.append(f"{GLO90}/{name}/{name}.tif")
        return coarse + list(super().source_files(year, bbox))       # later files lie on top: 30 m wins
