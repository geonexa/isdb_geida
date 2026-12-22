# Cropland and irrigated area

**Question:** Where are crops grown, which land is irrigated, and how has it changed?

## Method

1. The land cover map of each chosen year is read. These classes count as cropland: rainfed cropland (10, 11, 12),
   irrigated or post-flooding cropland (20), and mosaics with more than half cropland (30). Mosaics that are mostly
   natural vegetation (40) don't count.
2. The area of each class is added up per year, for the area and each administrative unit. Pixels on the border count
   for the part inside.
3. **Change** compares the first with the last year: new cropland, land no longer cropland, and cropland that became
   or stopped being irrigated.

## Data

ESA Climate Change Initiative Land Cover v2.0.7 (1992 to 2015) and its continuation by the Copernicus Climate Change
Service, v2.1.1 (2016 to 2020), 300 m, read from Microsoft Planetary Computer.

## Outputs

Cropland, its share, irrigated cropland and the change; a chart and table per year; a table per administrative unit;
maps of the cropland and of the change; CSV.

## Limitations

- A 300 m pixel (9 ha) has one class: small fields and small irrigation schemes are missed, and mixed farmland can be
  counted as all cropland. Compare with Land cover composition (10 m) for the area today.
- Irrigation is mapped mostly where it is large, such as river valleys and rice. No irrigated land on the map doesn't
  prove there is none.
- The maps are made to be stable over time, so change shows late and can be too small.
- The data ends in 2020.
