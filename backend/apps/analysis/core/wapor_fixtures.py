"""Made-up WaPOR data for tests: periods as FAO lists them, and a window reader that gives known values."""
import numpy as np
import rasterio

RES = {"PCP": 0.05, "RET": 0.3}


def fake_periods(mapset):
    """2018 to October 2026 (complete years to 2025)."""
    months = [f"{y}-{m:02d}" for y in range(2018, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
    if mapset.endswith("-A"):
        return [str(y) for y in range(2018, 2026)]
    return months if mapset.endswith("-M") else [f"{m}-D{d}" for m in months for d in (1, 2, 3)]


def reader(value):
    """A wapor.read_window that returns value(product, period, lon, lat) on a grid like the product's."""
    def read(mapset, period, bbox):
        product = mapset.split("-")[1]
        res = RES.get(product, 0.0029296875)
        w, s, e, n = bbox
        w, n = np.floor(w / res) * res, np.ceil(n / res) * res
        cols, rows = int(np.ceil((e - w) / res)), int(np.ceil((n - s) / res))
        lon, lat = np.meshgrid(w + (np.arange(cols) + 0.5) * res, n - (np.arange(rows) + 0.5) * res)
        data = np.broadcast_to(np.asarray(value(product, period, lon, lat), "float32"), lon.shape).copy()
        return data, rasterio.Affine(res, 0, w, 0, -res, n), "EPSG:4326"
    return read
