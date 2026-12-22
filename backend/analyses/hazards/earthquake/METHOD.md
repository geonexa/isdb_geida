# Earthquake hazard

**Question:** How strong could shaking be, who lives there, and which earthquakes happened nearby?

## Method

1. **Expected shaking** is the peak ground acceleration on rock with a 10% chance of being exceeded in 50 years, which is
   once in 475 years on average. Many building codes use this level. It is given in g, the pull of gravity.
2. It is put in four classes, those of the Global Seismic Hazard Assessment Program: low (under 0.08 g), moderate
   (0.08–0.24 g), high (0.24–0.40 g) and very high (over 0.40 g). People are counted per class on the 100 m population grid.
3. **Past earthquakes** are read from the USGS catalogue: those in the area and up to the chosen distance around it, with
   magnitude, depth and straight-line distance from the area.

## Data

| Data | Source |
|---|---|
| Expected shaking, about 5 km | GEM Global Seismic Hazard Map 2023.1 (CC BY-NC-SA 4.0: non-commercial use, share alike) |
| Past earthquakes | USGS ANSS Comprehensive Earthquake Catalog (public domain), read again every week |
| Population, 100 m | WorldPop R2025A, or GHSL R2023A |

## Outputs

Hazard class, people where it is high, number of earthquakes and the largest; tables of the classes, administrative
units and largest earthquakes; earthquakes per year; maps of the shaking and the epicentres; CSV of all earthquakes.

## Limitations

- The shaking is for rock. Soft soil and basins shake more, and landslides or liquefaction are not included.
- The map is global, about 5 km: use it to compare places. Structures are designed with the national building code and a
  site study.
- A low class doesn't rule out a damaging earthquake.
- Before about 1970 the catalogue misses many earthquakes, above all the smaller ones, so the years can't be compared.
- An epicentre is where the rupture starts. A large earthquake breaks a fault over tens to hundreds of km, so a place
  far from the epicentre can still be shaken hard.
