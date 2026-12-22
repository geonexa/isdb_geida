# Water productivity and gap

**Question:** How much biomass is produced per m³ of water, and what could be gained?

## Method

1. Yearly water productivity and the water it refers to are read for each chosen year: **gross** counts all water
   used (evapotranspiration), **net** only the water used by plants (transpiration).
2. Productivity = biomass ÷ water, both added up over the years, for each pixel, administrative unit and the area.
3. **Target:** the productivity that 95% of the land stays below (you can change the share). It is reached by land
   in the same area, so it is realistic for the local climate.
4. **Gap:** how far the area's average is below the target. For the land below it, the analysis gives the extra
   biomass with the same water, **or** the water saved for the same biomass, per year.
5. **Cropland only** uses the 300 m pixels whose centre ESA WorldCover maps as cropland.

## Data

FAO WaPOR v3 level 1 (GBWP or NBWP, with AETI or T), 300 m, complete years from 2018; ESA WorldCover 2021.

## Outputs

Productivity, target, gap, extra biomass and water saving; a chart and table per year; a table per administrative
unit; maps of productivity and gap; CSV.

## Limitations

- Biomass is all dry plant matter, not yield. Crop yield needs a harvest index and moisture content per crop.
- The gain is an upper limit: part of the gap comes from soils, slopes, crop types and rainfall, not management.
- Different crops have different productivity, so compare areas with similar crops.
