# Heat (land surface temperature)

**Question:** Where and when is the land hottest, and is it hotter than normal?

## Method

1. The land surface temperature is read for every 8-day date of the chosen year and the normal years, by day (the
   satellite passes in the early afternoon) or by night (after midnight). Cloudy pixels have no value.
2. For each pixel and date, the mean of the normal years is calculated; the chosen year is never part of it. A pixel
   needs at least five years with a value on a date.
3. The **difference from normal** is the mean difference over the dates of the period that could be seen. The same
   dates are compared, so a cloudy month doesn't make a year look cooler.
4. Months are the mean of their dates. The area and each administrative unit get the mean of their pixels; pixels on
   the border count for the part inside. A date counts when at least 30% of the place could be seen.

## Data

MODIS Aqua MYD11A2 v061, 1 km, every 8 days (NASA LP DAAC), read from Microsoft Planetary Computer. Offered from 2003 to
2024.

## Outputs

Mean temperature, difference from normal, hottest month and rank; the months against normal; the difference in each
year; tables per month and administrative unit; maps of the temperature and the difference; CSV.

## Limitations

- This is the temperature of the ground, roofs and plants, not of the air: dry bare land can be 10 to 20 °C hotter
  than the air at midday. It doesn't give the number of hot days people feel.
- Only clear moments are measured, so rainy seasons are represented by their sunny spells.
- A 1 km pixel mixes buildings, trees and water.
- The Aqua satellite has passed over later in the day each year since 2022. Checked over three deserts, values stay
  comparable up to 2024; in 2025 and 2026 daytime values read 1 to 4 °C too cool, so those years aren't offered.
  Differences under 0.5 °C are reported as about normal.
