# Soil properties

**Question:** What are the soil texture, pH, organic carbon and fertility?

## Method

1. Each SoilGrids 2.0 map (sand, silt, clay, pH, organic carbon, nitrogen, nutrient-holding capacity,
   stones, bulk density) is read at its six depths, 0–5 to 100–200 cm, for the area of influence and
   converted to the units shown. Only the parts covering the area are read, at 250 m in the area's UTM zone.
2. For the chosen depth (0–30, 30–100 or 0–100 cm), the depth layers are averaged, weighted by their
   thickness.
3. The soil texture is the USDA class (12 classes, sand to clay) of the averaged sand, silt and clay.
4. pH is grouped into six classes, from very acidic (below 4.5) to very alkaline (8.5 and more). The first four
   limits of the organic carbon map are FAO's classes (2, 6, 12 and 20 g/kg).
5. Means and areas count each pixel by the share of it inside the area (or administrative unit), so small sites
   are measured too. Places with no soil data are left out and reported when they cover 1 % or more.
6. For pH, organic carbon and clay, the mean of SoilGrids' low (5 %) and high (95 %) estimates is given: the true
   value at a place is expected to lie between them nine times out of ten. Over a depth range the layers' limits
   are averaged, which is approximate.

## Data

| Input | Dataset | Resolution | Period | Licence |
|---|---|---|---|---|
| Soil | SoilGrids 2.0, ISRIC – World Soil Information (Poggio et al. 2021, SOIL 7, 217–240), files.isric.org | 250 m | 2020 release, from soil profiles of many years | CC BY 4.0 |

## Outputs

| Output | Meaning |
|---|---|
| `texture` | Soil texture class covering most land |
| `ph`, `organic_carbon` | Mean pH and organic carbon (g/kg) at the chosen depth |
| `carbon_stock` | Mean organic carbon held in the top 30 cm (t/ha), whatever depth is chosen |
| `texture_depth`, `carbon_depth` | Charts: sand, silt and clay, and organic carbon, by depth |
| `texture_classes`, `ph_classes` | Area and share per texture and pH class |
| `by_depth` | Every property at the six depths |
| `certainty` | Mean, spread over the area, and low and high estimates |
| `per_zone` | Main texture and mean properties per administrative unit |
| `texture_map`, `ph_map`, `carbon_map`, `extra` | Maps, with the values as GeoTIFF |

## Limitations

SoilGrids is a global model trained on soil profiles, which are sparse in many countries: it shows
the general pattern, not the soil of a field or a building plot. Use it for early planning and to
decide where to sample. It has no data for water, ice, bare rock and dense cities, and it doesn't
give soil depth to rock, salinity, or available phosphorus and potassium.
