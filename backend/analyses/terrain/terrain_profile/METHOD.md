# Terrain profile

**Question:** How does the ground rise and fall along a line, and where is it too steep?

## Method

1. The line is drawn on the map or taken from a line layer of the project. Lines of a layer that touch end to end
   are joined; if several separate lines remain, the longest is used and the summary says so.
2. The elevation (Copernicus DEM GLO-30) is read about every 30 m along the line, between the four nearest pixels
   (bilinear).
3. It is averaged over 150 m along the line, so that the noise of single pixels doesn't look like steep ground.
4. The gradient of each 30 m interval is the rise per 100 m of distance, averaged with the intervals next to it.
   Intervals are gentle (up to half the chosen limit), moderate (up to the limit) or over the limit, uphill or
   downhill. Neighbouring intervals over the limit form one section.
5. Total climb and descent count only rises and falls of 5 m or more; smaller ones are noise in the elevation
   model and would add up to a false climb on flat ground.

## Data

| Input | Dataset | Resolution | Period | Licence |
|---|---|---|---|---|
| Elevation | Copernicus DEM GLO-30 (ESA), via Earth Search STAC / AWS Open Data | 30 m | Static | Copernicus DEM licence, free with attribution |

## Outputs

| Output | Meaning |
|---|---|
| `length`, `lowest`, `highest` | Length of the line on the map, and its lowest and highest points |
| `climb`, `descent` | Total climb and descent from start to end |
| `steepest`, `over_limit` | Steepest gradient, and the length steeper than the limit |
| `profile` | Chart: elevation against distance from the start |
| `gradients`, `steep_sections` | Length per gradient class, and where each steep section starts and ends |
| `line`, `ends` | The line coloured by gradient, and its start and end |
| `csv`, `gpkg` | Elevation and gradient at every station, and the line as a GeoPackage |

## Limitations

Lines can be 100 m to 300 km long. The elevation model shows the natural surface at 30 m, including treetops and
buildings: it has no cuttings, embankments, bridges or tunnels, and averaging hides steep ground shorter than
about 150 m. An existing road is usually less steep than the land it crosses. Use a survey for design.
