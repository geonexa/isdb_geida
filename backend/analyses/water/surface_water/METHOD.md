# Surface water occurrence and change

**Question:** Where is water permanent or seasonal, and is it changing?

## Method

1. JRC's yearly maps are read for the chosen years (1984 to 2021). Each 30 m pixel is land, **seasonal water**
   (there part of the year), **permanent water** (there all year) or not seen.
2. The area of each class is added up per year. A year when Landsat saw less than 80% of the places that were ever
   water has no figures and shows as a gap: common before 2000, when there were few images.
3. JRC adds a place to its yearly maps when it first holds water. Places added from 2015 on are blank in the
   earlier maps; they count as land there.
4. **How often there was water** is the share of the years a pixel was seen in which it had water.
5. **What changed** compares the first with the last years. Up to three years at each end are combined (the middle
   class counts), so that one wet or dry year doesn't decide.

## Data

JRC Global Surface Water v1.4, yearly water classification 1984–2021 and occurrence, from Landsat, 30 m (Pekel et al.
2016). JRC hasn't published yearly maps after 2021.

## Outputs

Permanent and seasonal water, new and lost water; a chart and table per year; tables of changes and per
administrative unit; maps of how often there was water, what changed and the last year; CSV.

## Limitations

- Streams, canals and ponds narrower than about 30 m, and water under plants, aren't seen.
- The sea counts as permanent water where the area reaches the coast.
- Later releases find small and short-lived water better, so a jump in small areas after 2015 may come from the data.
- The data ends in 2021: use recent satellite images for the situation today.
