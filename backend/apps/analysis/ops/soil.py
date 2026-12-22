"""Soil helpers: averages over a depth range, USDA texture classes and pH / organic carbon groups."""
import numpy as np

# class: (name, colour), in the order of the USDA texture triangle from coarse to fine
TEXTURES = {
    1: ("Sand", "#FFF3B0"), 2: ("Loamy sand", "#FBD87F"), 3: ("Sandy loam", "#F2B75B"), 4: ("Loam", "#C98F4E"),
    5: ("Silt loam", "#A8B87C"), 6: ("Silt", "#CFE0A5"), 7: ("Sandy clay loam", "#E58A5B"), 8: ("Clay loam", "#B5694A"),
    9: ("Silty clay loam", "#7F9C74"), 10: ("Sandy clay", "#CF5C4A"), 11: ("Silty clay", "#5B7B8C"), 12: ("Clay", "#8A3B3B"),
}
PH_BREAKS = [4.5, 5.5, 6.5, 7.5, 8.5]
PH_CLASSES = [("Very acidic (below 4.5)", "#B2182B"), ("Acidic (4.5–5.5)", "#EF8A62"), ("Slightly acidic (5.5–6.5)", "#FDDBC7"),
              ("Neutral (6.5–7.5)", "#D9EF8B"), ("Alkaline (7.5–8.5)", "#67A9CF"), ("Very alkaline (8.5 and more)", "#2166AC")]
SOC_BREAKS = [2, 6, 12, 20, 40]          # g/kg; the first four are FAO's organic carbon classes (0.2, 0.6, 1.2, 2 %)
SOC_CLASSES = [("Below 2 g/kg", "#FFF7DC"), ("2–6 g/kg", "#EBD9A3"), ("6–12 g/kg", "#C9A66B"), ("12–20 g/kg", "#96703F"),
               ("20–40 g/kg", "#5F4326"), ("40 g/kg and more", "#2E1F12")]


def depth_mean(layers, thickness):
    """Mean of arrays weighted by the thickness of their depth intervals (NaN where any of them has no data)."""
    total = float(sum(thickness))
    return sum(a * (t / total) for a, t in zip(layers, thickness))


def texture(sand, silt, clay):
    """USDA texture class (TEXTURES) from sand, silt and clay in any common unit; NaN where one is missing."""
    total = sand + silt + clay
    with np.errstate(invalid="ignore", divide="ignore"):
        sa, si, cl = (np.where(total > 0, 100 * v / total, np.nan) for v in (sand, silt, clay))
        rules = [                                        # first match wins
            (si + 1.5 * cl < 15, 1),
            (si + 2 * cl < 30, 2),
            ((cl < 12) & (si >= 80), 6),
            ((cl < 27) & (si >= 50), 5),
            ((cl < 7) | ((cl < 20) & (sa > 52)), 3),
            ((cl < 27) & (si >= 28), 4),
            ((cl < 35) & (sa > 45), 7),
            (sa > 45, 10),
            ((cl < 40) & (sa > 20), 8),
            (cl < 40, 9),
            (si >= 40, 11),
        ]
        out = np.select([r for r, _ in rules], [float(k) for _, k in rules], default=12.0)
    return np.where(np.isfinite(sa), out, np.nan).astype("float32")
