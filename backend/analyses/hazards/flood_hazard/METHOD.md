# Flood hazard

**Question:** Which land floods, how deep and how often, and who lives there?

## Method

1. The depth of river floods is read for return periods of 10, 20, 50, 75, 100, 200 and 500 years. A 100-year flood has
   a 1% chance of happening in any year; it can happen two years in a row.
2. **Permanent water** (rivers and lakes) is part of JRC's depth maps. It is left out, using JRC's own map of it and the
   permanent water of ESA WorldCover, so only land that is normally dry counts.
3. All maps are put on the 100 m population grid (nearest value).
4. **How often**: the most frequent of the seven floods that reaches each place.
5. **What is reached** by the chosen flood: people and land cover by cell, roads by points every 50 m along them, schools
   and health facilities by their position. One mapped twice under the same name counts once.

## Data

| Data | Source |
|---|---|
| Flood depth and permanent water, 90 m | JRC, Copernicus CEMS-GloFAS flood hazard maps v2.1 (ODbL 1.0); when JRC's server is closed, the same files from their copy on Source Cooperative |
| Population, 100 m | WorldPop R2025A, or GHSL R2023A |
| Cropland, built-up land and open water | ESA WorldCover, 10 m, read at 100 m |
| Roads, schools, health facilities | OpenStreetMap |

## Outputs

Flooded land, people and mean depth; what is reached; area and people by depth and by return period; a table per
administrative unit; maps of the depth and of how often land floods.

## Limitations

- Rivers only: flash floods, coastal floods, heavy rain in towns and small streams are not in the maps. No flooding on
  the map doesn't mean no flood risk.
- Dykes, dams and drainage are not taken into account, so protected land can show as flooded.
- A global model at 90 m: right for comparing places, not for designing a structure. Depths can be wrong where the
  terrain data is, above all in narrow valleys and where they exceed 10 m.
- Along the shores of lakes and wide rivers, narrow strips can show as flooded where the maps draw the shore differently.
- Roads, schools and health facilities are only counted where OpenStreetMap has them.
