# Seasonal profile and anomaly

**Question:** Is this season's vegetation better or worse than normal?

## Method

1. The vegetation index (NDVI or EVI) is read for every 16-day date of the chosen year and the normal years. Pixels
   MODIS marks as cloud, snow or missing are left out.
2. For each pixel and date, the mean, lowest and highest value of the normal years is calculated. The chosen year is
   never part of its own normal. A pixel needs at least five years with a value on a date.
3. The **difference from normal** is the mean difference over the dates of the period that could be seen. The same
   dates are compared, so a cloudy month doesn't make a year look better or worse.
4. **Vegetation condition** (Vegetation Condition Index) places the value between the lowest (0) and highest (100) of
   the normal years. Under 40 counts as poor.
5. The area and each administrative unit get the mean of their pixels; pixels on the border count for the part inside.
   A date counts when at least 30% of the place could be seen.

## Data

MODIS Terra MOD13Q1 v061, 250 m, every 16 days (NASA LP DAAC), read from Microsoft Planetary Computer. Offered from
2001; new dates appear a few weeks after they end.

## Outputs

Mean index, difference from normal, share in poor condition and rank; the profile through the year against normal,
lowest and highest; the difference in each year; tables of condition and per administrative unit; maps of the
difference, the condition and the index; CSV.

## Limitations

- A 250 m pixel (6 ha) mixes small fields with what is around them. Use Vegetation indices (Sentinel-2, 10 m) for single fields.
- Greenness isn't yield, and a difference can also come from a change of land use.
- In very cloudy seasons few dates remain; the profile shows the gaps.
- The Terra satellite has passed over a little earlier in the day each year since 2020. Compared with its twin Aqua,
  this changes the index by about 0.01, so differences under 0.02 are reported as about normal.
