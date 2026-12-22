# Aspect

**Question:** Which way do the slopes face?

## Method

1. The Copernicus DEM GLO-30 is clipped to the area of influence plus a 250 m margin and
   reprojected to the area's UTM zone.
2. Aspect, the compass direction a slope faces (down-slope), is computed with Horn's 3×3
   method (as `gdaldem aspect`), in degrees clockwise from north.
3. Land flatter than the threshold (default 2° of slope) is classed *flat*: its direction has
   no meaning. The rest is grouped into eight directions of 45° each (north = 337.5°–22.5°).
4. The area facing each direction is counted for the area of influence and per
   administrative unit. The main direction is the one faced by most of the *sloping* land.
5. The side facing the equator, which gets the most sun, is reported: south, south-east and
   south-west in the northern hemisphere; north, north-east and north-west in the southern.
   Sea (exactly 0 m in the elevation model) is left out.

## Data

| Input | Dataset | Resolution | Period | Licence |
|---|---|---|---|---|
| Elevation | Copernicus DEM GLO-30 (ESA) | 30 m | Static | Copernicus DEM licence, free with attribution |

## Outputs

| Output | Meaning |
|---|---|
| `main_direction` | Direction faced by the largest area of sloping land |
| `flat_share` | Share of the area flatter than the threshold |
| `equator_facing_share` | Share of the area facing the equator (south sides in the northern hemisphere, north sides in the southern) |
| `directions` | Area facing each direction, and flat, as a share of the area and of the sloping land |
| `per_zone` | Main direction and flat share per administrative unit |
| `aspect` | Aspect map in nine classes |

## Limitations

On gentle slopes aspect is sensitive to small errors in the elevation model; the flat
threshold hides the least reliable pixels. Between the tropics the sun passes overhead, so the
sunnier side changes with the season.
