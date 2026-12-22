"""Profiles along a line: evenly spaced stations, elevation, smoothing, gradient, climb and descent."""
import math

import numpy as np
import shapely


def stations(line, step):
    """(distances, points) about every `step` metres along a shapely line, both ends included."""
    n = max(4, math.ceil(line.length / step))
    dist = np.linspace(0, line.length, n + 1)
    return dist, shapely.get_coordinates(shapely.line_interpolate_point(line, dist))


def sample(r, pts):
    """Bilinear values of a raster at points in its CRS; the nearest pixel where a neighbour has no data."""
    c, w = (pts[:, 0] - r.transform.c) / r.transform.a - 0.5, (pts[:, 1] - r.transform.f) / r.transform.e - 0.5
    rows, cols = r.data.shape
    c0, r0 = np.clip(np.floor(c).astype(int), 0, cols - 2), np.clip(np.floor(w).astype(int), 0, rows - 2)
    fc, fr = np.clip(c - c0, 0, 1), np.clip(w - r0, 0, 1)
    z = r.data.astype("float64")
    out = (z[r0, c0] * (1 - fc) + z[r0, c0 + 1] * fc) * (1 - fr) + (z[r0 + 1, c0] * (1 - fc) + z[r0 + 1, c0 + 1] * fc) * fr
    near = z[np.clip(np.rint(w).astype(int), 0, rows - 1), np.clip(np.rint(c).astype(int), 0, cols - 1)]
    return np.where(np.isfinite(out), out, near)


def smooth(z, size):
    """Moving average over `size` stations (made odd), narrowing evenly towards the ends so they aren't biased; NaN stays NaN."""
    half = max(0, int(size) // 2)
    n = len(z)
    ok = np.isfinite(z)
    s, k = (np.concatenate([[0.0], np.cumsum(v)]) for v in (np.where(ok, z, 0.0), ok.astype(float)))
    i = np.arange(n)
    h = np.minimum(half, np.minimum(i, n - 1 - i))
    count = k[i + h + 1] - k[i - h]
    return np.where(ok, (s[i + h + 1] - s[i - h]) / np.maximum(count, 1), np.nan)


def gradient(dist, z):
    """Gradient in percent of every interval between stations, taken over the two intervals around it where they exist."""
    g = 100 * np.diff(z) / np.diff(dist)
    pair = np.convolve(np.where(np.isfinite(g), g, 0), [0.25, 0.5, 0.25], mode="same")
    whole = np.convolve(np.isfinite(g).astype(float), [0.25, 0.5, 0.25], mode="same")
    return np.where(np.isfinite(g), pair / np.maximum(whole, 1e-9), np.nan)


def climb(z, min_change):
    """(total climb, total descent) counting only rises and falls of at least min_change metres."""
    v = z[np.isfinite(z)]
    if v.size < 2:
        return 0.0, 0.0
    up = down = 0.0
    way, lo, hi = 0, v[0], v[0]          # way: 1 rising from lo, -1 falling from hi, 0 not decided yet
    for h in v[1:]:
        if way == 0:
            lo, hi = min(lo, h), max(hi, h)
            way = 1 if h - lo >= min_change else -1 if hi - h >= min_change else 0
            if way == 1:
                hi = h
            elif way == -1:
                lo = h
        elif way == 1:
            hi = max(hi, h)
            if hi - h >= min_change:     # the rise ended at hi
                up, way, lo = up + hi - lo, -1, h
        else:
            lo = min(lo, h)
            if h - lo >= min_change:     # the fall ended at lo
                down, way, hi = down + hi - lo, 1, h
    if way == 1:
        up += hi - lo
    elif way == -1:
        down += hi - lo
    return float(up), float(down)


def classes(grad, limit):
    """0 up to half the limit, 1 up to the limit, 2 above it (steepness either way), -1 without data."""
    a = np.abs(grad)
    out = np.where(a > limit, 2, np.where(a > limit / 2, 1, 0))
    return np.where(np.isfinite(a), out, -1)


def runs(flags):
    """[(start, end)] of consecutive True values, end exclusive (so it is also the last station of the section)."""
    f = np.concatenate([[0], np.asarray(flags).astype(int), [0]])
    d = np.diff(f)
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist()))


def chart_step(length, points):
    """A readable step (1, 2, 2.5 or 5 × a power of ten) giving at most `points` steps over a length."""
    raw = max(length, 1e-6) / points
    mag = 10 ** math.floor(math.log10(raw))
    return next(k * mag for k in (1, 2, 2.5, 5, 10) if k * mag >= raw * (1 - 1e-9))


def chart_ticks(length, step, ticks=8):
    """Label every n-th chart point, so that at most `ticks` labels fall on readable distances."""
    t = chart_step(length, ticks)
    while abs(t / step - round(t / step)) > 1e-6:
        t = chart_step(t * 1.01, 1)
    return max(1, round(t / step))


def write_gpkg(geojson_path, gpkg_path):
    from osgeo import gdal
    gdal.UseExceptions()
    gdal.VectorTranslate(str(gpkg_path), str(geojson_path), format="GPKG", layerName="profile")
    return gpkg_path
