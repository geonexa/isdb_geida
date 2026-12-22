# Precipitation

**Question:** How much rain falls in the area, by month, by year and in an average year?

## Method

1. Choose the **time step**:
    - **Monthly:** every month of one year, each with its map, and their total.
    - **Annual:** the total of one year.
    - **Annual average:** the mean of the yearly totals from one year to another, and the total of each year.
2. Rainfall is read from FAO's yearly or monthly layers for the window around the area.
3. The depth over the area is the mean of the pixels, weighted by the area of each pixel inside the border, so a
   site smaller than one 5 km pixel gets that pixel's value. The volume is depth × area (1 mm on 1 km² = 1,000 m³).

## Data

FAO WaPOR v3 level 1 precipitation, made from CHIRPS (satellites and rain gauges), about 5 km.

WaPOR data is offered from 2018 to **two months ago**, because FAO publishes the newest months late and sometimes
revises them. Annual figures need a complete year; the running year can be seen by month.

## Outputs

Depth and volume; highest and lowest month or year; a chart and table per month or year; a table per administrative
unit; a map of the total or average and, for monthly, one per month; all values as CSV.

## Limitations

- The annual average covers 2018 onwards at most. Climate normals use 30 years, so read it as recent, not long-term.
- At 5 km, single storms and rain on mountain slopes are smoothed out. Use gauge data for design rainfall.
