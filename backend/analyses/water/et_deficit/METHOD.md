# ET deficit and water stress

**Question:** Where and when are land and crops short of water?

## Method

1. Actual evapotranspiration (the water really used, 300 m) and reference evapotranspiration (the demand of the
   atmosphere, about 30 km) are read for every year, season or month in the chosen period.
2. **Demand met** = actual ÷ reference, from the sums over the period. **Shortfall** = reference − actual, in mm.
3. **Short of water** is the land that meets less than the share you set (40% by default).
4. With **Cropland only**, just the 300 m pixels whose centre ESA WorldCover maps as cropland count.

## Data

FAO WaPOR v3 level 1 (AETI, RET); ESA WorldCover 2021 for cropland.

WaPOR data is offered from 2018 to **two months ago**, because FAO publishes the newest months late and sometimes
revises them. A year counts only when all of its months are there.

## Outputs

Demand met, shortfall, land short of water and the driest period; charts of demand met and of demand against use;
tables per time step, class and administrative unit; maps of demand met and shortfall; all values as CSV.

## Limitations

- The demand is that of well-watered short grass. A crop needs less when young and more at its peak, and bare or
  fallow land uses little, so a low share isn't always stress. Choose the growing season to judge crops.
- Reference evapotranspiration is about 30 km: local wind and hills are not in it.
- Irrigated fields smaller than 300 m are mixed with dry land around them.
