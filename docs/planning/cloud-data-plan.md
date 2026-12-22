# Data in our cloud bucket: plan

Status: planned, 22 December 2026. Nothing in GEIDA reads the bucket yet. Not on the docs site.

GEIDA reads most data where its publisher hosts it. Some useful data can't be used that way. We download it once, prepare it,
keep it in our cloud bucket, and GEIDA reads it from there. First three: climate projections, GRACE water storage and
drought indices.

## 1. When data goes in the bucket

| Data is… | GEIDA does |
|---|---|
| Served by an API, or as cloud-optimised files | Reads it at the publisher. No copy |
| Vector reference data (boundaries, basins, rivers) | Database, see reference-data-plan.md |
| **Raster data that can't be read by area**: whole-world NetCDF or zip files, a login, or a slow or limited server | **Prepared copy in the bucket** |

The licence must allow us to share a copy, because the files can be opened by anyone with the link.

## 2. Where and how

- **Place:** bucket `wbwaterinfo` (Hetzner, Helsinki), folder `Terra_ECD/GEIDA_Data/`. `cc_projections/` already exists there.
- **Reading:** directly over HTTPS, no key:
  `https://wbwaterinfo.hel1.your-objectstorage.com/Terra_ECD/GEIDA_Data/<dataset>/<version>/<file>`
- **Map tiles:** TiTiler gets the same link, URL-encoded (`https%3A%2F%2Fwbwaterinfo...`), in its `url` parameter. Analyses use
  the plain link. Tested on 22 December 2026 with `AETI_WaPORv3/AETI_WaPORv3_2025.tif` (3.6 GB): both work, and an area of
  60 by 50 km is read in about 2 seconds.
- **Not from the browser directly:** the bucket sends no CORS header, so files go through TiTiler or GEIDA's server.
- **Uploading:** needs a key. It stays with the person who uploads, never in the repository or in GEIDA.
- **One setting**, `GEIDA_DATA_URL`, holds the address up to `GEIDA_Data`, so the data can move to IsDB's storage at
  hand-over without a code change.
- **Format:** cloud-optimised GeoTIFF (COG), so only the project's area is read. Original NetCDF files are not read by GEIDA.
- **`catalog.json`** in `GEIDA_Data/` lists every dataset: files, unit, period, version, source link, licence, citation and
  date prepared. GEIDA can't list the folder over HTTPS, so it finds files through this list and fixed file names.

```
GEIDA_Data/
├── catalog.json
├── cc_projections/<version>/<indicator>/<scenario>_<period>.tif     bands: median, 10th and 90th percentile
├── grace_tws/<version>/tws_<year>.tif                               one band per month
└── drought/<index>/<version>/<index>_<year>.tif                     one band per month
```

## 3. First datasets

Sources checked on 22 December 2026. Sizes are estimates before compression, except GRACE.

| | Climate projections | GRACE water storage | Drought indices |
|---|---|---|---|
| **Source** | World Bank Climate Knowledge Portal, CMIP6 | CSR (University of Texas) mascons RL06.3 | Copernicus Global Drought Observatory SPI; ERA5-Drought SPEI |
| **Content** | Change in temperature, rainfall, hot days, heavy rain and dry spells; median of the models with 10th and 90th percentile | Monthly change in total water stored (surface, soil and groundwater together), against 2004–2009 | SPI: rainfall only. SPEI: rainfall and evaporation, so heat counts |
| **Resolution** | 0.25° (about 25 km) | 0.25° grid, but real detail is about 1° (120 km) or coarser | SPI 5 km; SPEI 0.25° |
| **Period** | 2020–2039 to 2080–2099, by scenario (SSP) | April 2002 to September 2026, some months missing | SPI from 1991; SPEI from 1940 |
| **Access** | Open, one NetCDF file per indicator, scenario and period | Open, one NetCDF file of 114 MB | SPI open, about 0.5 GB a year; SPEI needs a free Copernicus account |
| **Size in the bucket** | About 2 GB for 10 indicators, 4 scenarios and 4 periods (yearly values) | Under 0.2 GB | SPI-3 monthly about 6 GB; SPEI about 2 GB per index from 1991 |
| **Update** | Only on a new release | Monthly | Monthly |
| **Licence** | CC BY 4.0 in its catalogue, ODbL on AWS: to confirm | Asks for acknowledgement and citation; no licence text found: **confirm before upload** | CC BY 4.0 |
| **Used in** | Climate profile and outlook (hazards-plan.md) | New analysis, Water resources: Water storage trend | Drought (hazards-plan.md) |

**Limits to show users**

- **GRACE is regional.** A project area is usually smaller than one of its cells. Show the trend of the surrounding region or
  basin, never a map inside the project, and don't call it groundwater.
- **Climate projections** compare districts and countries, not sites. Always show the range between models.

## 4. Steps

| # | Step | Done when |
|---|---|---|
| 1 | Test one file from `cc_projections/`: opens over HTTPS, part reads work, format is right | A small area is read from it |
| 2 | Confirm the two open licences | Written in `catalog.json` |
| 3 | Preparation script per dataset: download, convert to COG, check | Values equal the source at sample points |
| 4 | Upload, one dataset at a time: climate projections, GRACE, drought | Files open over HTTPS |
| 5 | GEIDA reads the bucket: `GEIDA_DATA_URL`, reader, tests | An area's values equal the source |
| 6 | Build the analyses: Climate profile and outlook, Water storage trend, Drought | Checked on a real area |
| 7 | Monthly update of GRACE and drought | New month appears without manual work |

## 5. To decide

1. What `cc_projections/` holds now: which source, indicators, scenarios and format. It decides whether step 3 is needed for it.
2. The bucket is named for another project (`wbwaterinfo`). Fine for development; IsDB should have its own at hand-over.
