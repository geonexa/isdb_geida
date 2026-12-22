# Climate and natural hazards: analysis plan

Status: Heat, Flood hazard and Earthquake hazard are built (2026-12-22); the other four below are proposed. The user
confirmed that the licences are fine for IsDB's use, the GEM map included.
Category `hazards` in `backend/analyses/hazards/`.

## 1. What is built

**Heat (land surface temperature)**, MODIS, 1 km, 2003 to 2024. Checked on a real area in Uganda for 2022: the
area's daytime mean equals a separate calculation from NASA's files on all 11 dates compared that had data. No change needed.

## 2. Proposed analyses

Every hazard analysis also says **what is exposed**: people, cropland and (where mapped) buildings and roads in the
hazard zone. This replaces the separate planned entry *Exposure to hazards*.

| # | Analysis | Answers | Main result | Main data | Phases |
|---|---|---|---|---|---|
| 1 | Flood hazard | Which land floods, how deep and how often? | Map of depth for a chosen return period (10 to 500 years); area and people by depth | JRC / Copernicus river flood maps, 90 m | PPRR, PIASR |
| 2 | Drought | Is the area in drought now, and how often does it happen? | Rainfall index since 1991, drought years, share of the area in drought, with the vegetation condition | Copernicus Global Drought Observatory SPI, 5 km; MODIS vegetation (in use) | PPRR, PIASR, PCR |
| 3 | Climate profile and outlook | What is the climate, how has it changed, and what is expected by 2050? | Monthly normals, trend since 1981; change in temperature, hot days, heavy rain and dry spells | NASA POWER, about 50 km; World Bank Climate Knowledge Portal (CMIP6), 25 km | PPRR |
| 4 | Landslide susceptibility | Where are slopes prone to landslides? | Map in five classes; people, roads and buildings in the high classes | NASA global susceptibility map, 1 km | PPRR |
| 5 | Earthquake hazard | How strong could shaking be, and what has happened nearby? | Past earthquakes by size and distance; expected shaking | USGS catalogue; GEM hazard map (terms, see section 4) | PPRR |
| 6 | Observed flooding | Where did water spread in a chosen period? | Map of flooded land and how often, by date | Copernicus Global Flood Monitoring, Sentinel-1, 20 m | PIASR, PCR |

## 3. Data tested (2026-12-22)

| Source | Test | Result | Licence |
|---|---|---|---|
| JRC river flood v2.1 | 100-year depth, Sylhet and Moroto | Reads only the area, under 2 s for both | Open Database License 1.0 |
| Copernicus SPI (from CHIRPS v3) | SPI-3 of 2026, Moroto | Works; 1991 to November 2026, every 10 days. One file of about 0.5 GB per year | CC BY 4.0 |
| NASA POWER | Monthly 1981 to 2025, one point | Works, no key | NASA open data; to confirm |
| World Bank CCKP | Hot days, 5-day rain, dry spells, temperature, Uganda | Works, no key; country values tested, grid files exist | CC BY 4.0 in its catalogue, ODbL on AWS: to confirm |
| NASA landslide susceptibility | Nepal | Reads only the area | NASA open data; to confirm |
| USGS earthquakes | Magnitude 5+ in SE Türkiye since 1950 | Works, no key: 94 events, largest 7.8 | US public domain; to confirm |
| Copernicus GFM | June 2022 floods, Sylhet | Works: 25 images; archive searched back to 2017 | Copernicus data is free and open by EU law; GFM's own terms to confirm |

## 4. Data with limits

| Source | Limit |
|---|---|
| GEM seismic hazard map 2023.1 and 2026.1 | CC BY-NC-SA: non-commercial. IsDB should confirm its use qualifies. Without it, analysis 5 shows past earthquakes only |
| World Bank / Arup landslide hazard map | CC BY-NC: same question. NASA's map is used instead |
| CHIRPS v3 (rain) and CHIRTS-ERA5 (air temperature), 5 km | The server refuses many requests in a short time (error 429). Usable only as a copy on our server, downloaded slowly |
| STORM cyclone winds, 10 km | Public domain (CC0). The download didn't finish in the test. Can be a later analysis for coastal countries |
| Deltares coastal floods, 90 m | Open (CDLA-Permissive). File format needs an extra reader; not tested. Can be added to Flood hazard later |
| MODIS burned area, 500 m | Available where we already read MODIS. Can be a later wildfire analysis |
| UNEP / CDRI GIRI multi-hazard data | The site didn't answer |

## 5. Things to know

- **Flood hazard** covers rivers only: not flash floods, coastal floods or small streams, and no local flood defences are
  assumed. Its depths can be wrong where the terrain data is.
- **Landslide, climate and earthquake data are coarse** (1 to 50 km): good for comparing districts, not for one site.
- **Observed flooding** misses floods between satellite passes, and water under trees or between buildings.
- **Drought and climate projections** will be read from our cloud bucket: see [cloud-data-plan.md](cloud-data-plan.md).
  The drought files are about 18 GB for 36 years, less when cut to monthly values. Then only the newest file is refreshed.

## 6. Order

1. Flood hazard: data ready, most asked for in appraisal, and Site check (site-planning-plan.md) needs it too.
2. Drought (hidden from the Analyses tab until it is built, as are 3 and Landslide susceptibility).
3. Climate profile and outlook.
4. Landslide susceptibility and Earthquake hazard: small, one global map or service each.
5. Observed flooding: the largest work (many images, another map projection).
