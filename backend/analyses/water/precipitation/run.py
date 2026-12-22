"""Rainfall by month, year or as an annual average (FAO WaPOR v3 level 1, from CHIRPS), with maps."""
from apps.analysis.ops import water


def run(ctx):
    text, _, _ = water.depth_report(ctx, "PCP", words="of rain fell")
    ctx.summary(text + " Rainfall is estimated from satellites and rain gauges at about 5 km, so single storms and small valleys are smoothed out.")
