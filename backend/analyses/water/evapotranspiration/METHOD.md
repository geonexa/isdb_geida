# Evapotranspiration

**Question:** How much water do land and crops use, and how much of it goes through plants?

## Method

1. Choose the **data product**: actual evapotranspiration and interception (all water used), or one of its parts:
   transpiration (through plants), evaporation (from soil and open water) or interception (rain evaporated from leaves).
2. Choose the **time step**:
    - **Monthly:** every month of one year, each with its map, and their total.
    - **Annual:** the total of one year.
    - **Annual average:** the mean of the yearly totals from one year to another, and the total of each year.
3. Annual figures are read from FAO's yearly layers, months from the monthly ones. FAO publishes the parts per dekad
   (10 days) and per year only; their months are added up from the dekads (mm per day × days).
4. The depth over the area is the area-weighted mean of the pixels; the volume is depth × area.
5. For all water used per year (annual and annual average), the shares of the three parts are given as well.

## Data

FAO WaPOR v3 level 1: AETI, T, E and I, 300 m.

WaPOR data is offered from 2018 to **two months ago**, because FAO publishes the newest months late and sometimes
revises them. Annual figures need a complete year; the running year can be seen by month.

## Outputs

Depth and volume; highest and lowest month or year; the share used by plants; a chart and table per month or year; a
table per administrative unit; a map of the total or average and, for monthly, one per month; all values as CSV.

## Limitations

- Modelled from satellite images and weather data, not measured: compare places rather than single values.
- 300 m pixels mix small fields with their surroundings.
- One year may be wetter or drier than usual: compare it with the annual average.
