# Data sources

GEIDA does not store global datasets. It reads open data where its producers publish it,
cuts it to the area needed and caches the result. This page lists every source, how it is
read and what it may be used for.

!!! info "Display-only versus analysis-ready"
    Some layers come from map services that deliver *pictures* (coloured tiles). They are
    marked **View only** in the catalogue: they can be shown and printed, but not clipped,
    downloaded or used in analyses. Analyses and downloads use only sources that deliver
    *values* (cloud-optimised GeoTIFFs, OpenStreetMap features).

## Raster layers (the catalogue)

The catalogue lists the layers read as cloud-optimised files. It was made for the Data Catalog page, hidden for now; the
analyses, the Toolbox and the maps' basemaps read the same catalogue.

Cloud-optimised GeoTIFFs (COGs) are drawn and cut by TiTiler (`TITILER_URL`). Tiled
datasets (WorldCover, Copernicus DEM) are combined per request as an in-line GDAL VRT;
Copernicus DEM tiles are found through the Earth Search STAC API (`STAC_API_URL`).

| Group | Layer | Source | Resolution | Period | Use |
|---|---|---|---|---|---|
| Climate and water | Precipitation | FAO WaPOR v3 L1 (CHIRPS) | 5 km | 2018–2025, annual | Analysis |
| | Actual evapotranspiration, transpiration, evaporation, interception | FAO WaPOR v3 L1 | 300 m | 2018–2025, annual | Analysis |
| | Reference evapotranspiration | FAO WaPOR v3 L1 | 25 km | 2018–2025, annual | Analysis |
| | Surface water occurrence | JRC Global Surface Water | 30 m | 1984–2021 | Display; clips from JRC COG tiles |
| Vegetation and land | Land cover | ESA WorldCover | 10 m | 2020, 2021 | Analysis |
| | Land cover (yearly) | Esri / Impact Observatory | 10 m | 2017–2025 | View only |
| | Cropland, irrigation | ESA WorldCereal | 10 m | 2021 | View only |
| | NDVI, land surface temperature | MODIS via NASA GIBS | 1 km, 5 km | Monthly, 2010 onwards | View only |
| Crop water productivity | Biomass (global, L1; Africa and Near East, L2) | FAO WaPOR v3 | 300 m, 100 m | 2018–2025 | Analysis |
| | Gross and net biomass water productivity | FAO WaPOR v3 L1 | 300 m | 2018–2025 | Analysis |
| Terrain | Elevation, slope, hillshade | Copernicus DEM GLO-30 | 30 m | Static | Analysis |
| Population and imagery | Population | GPW v4 via NASA GIBS | 1 km | 2000–2020 | View only |
| | World Imagery Wayback | Esri | 0.3–1 m | Since 2014 | View only |

### Vector tile layers

| Group | Layer | Source | Resolution | Period | Use |
|---|---|---|---|---|---|
| Agriculture | Field boundaries | Fields of The World, 2nd Edition (CC BY 4.0), via Source Cooperative | Field polygons from Sentinel-2 (10 m) | 2017–2025, yearly | Display |

These are PMTiles archives (`kind: "pmtiles"` in the catalogue), read by the browser with
HTTP range requests: OpenLayers in the Data Catalog, MapLibre's `pmtiles://` protocol on the
project map. Each archive holds two source layers: `cells` (field density: the share of
land in fields, up to zoom 8, drawn on a linear magenta-to-green ramp as in the Fields of The
World app) and `fields` (polygons with a model `score`, from zoom 9, which users can filter by). They are not served or
clipped by GEIDA, so on the project map fields are drawn in full and there is no download.

The catalogue itself is data: `backend/apps/analysis/data/catalog.py` (`CATALOG`, `BASEMAPS`), shared by
the Data Catalog (viewing) and analyses (computing): every layer with cloud-optimised GeoTIFFs
behind it is also an analysis dataset under its id (`elevation`, `eta`, `precipitation`, `landcover`,
`surface-water`, …). For analyses the source files are found as the Data Catalog finds them
(a STAC search on Earth Search for the Copernicus DEM, a URL per year for WaPOR, tile grids for
WorldCover and JRC) and read directly with GDAL at their **native resolution** (30 m DEM, 10 m
WorldCover, 300 m WaPOR L1): only the byte ranges covering the area are fetched over HTTP, then
mosaicked, cut and reprojected to the area's UTM zone in one step (`apps/analysis/data/cog.py`).
WaPOR scale factors are applied. Areas above 150 million pixels are read coarser, and the run log
says so. Clips are cached in `DATA_DIR/<layer>/` and shared by analyses on the same
area. A layer added for viewing is ready for analysis.
Display-only services and their capabilities are documented in
[Open map services](../open-map-services.md).

### Analysis datasets outside the catalogue

Read the same way (in place, by area, native resolution, cached in `DATA_DIR/<id>/`), defined in
`backend/apps/analysis/data/` (`land.py`, `people.py`, `sentinel2.py` and the files named below):

| Dataset id | Content | Source and access | Resolution | Period | Licence |
|---|---|---|---|---|---|
| `lulc_annual` | Land use / land cover, 9 classes | Esri / Impact Observatory v02, Microsoft Planetary Computer (STAC search, anonymous SAS token) | 10 m | 2017–2023, yearly | CC BY 4.0 |
| `hansen_treecover2000`, `hansen_lossyear` | Tree canopy cover 2000, year of forest loss | Hansen / UMD Global Forest Change v1.12, Google Cloud Storage (10° tiles) | 30 m | 2000–2024 | CC BY 4.0 |
| `ftw_fields_2023` … `2025` | Field boundary polygons with model score and area | Fields of The World 2nd edition, Source Cooperative (GeoParquet per UTM zone, read by bounding box with GDAL's Parquet driver) | from 10 m imagery | 2023–2025 | CC BY 4.0 |
| Sentinel-2 L2A | Cloud-masked median composites of vegetation indices, built per run | Earth Search STAC (collection `sentinel-2-c1-l2a`), AWS Open Data COGs | 10 m (coarser for large areas) | 2017 onwards | Copernicus open data |
| `modis_mod13q1` | NDVI and EVI every 16 days, with pixel reliability (`data/modis.py`) | MODIS Terra MOD13Q1 v061, cloud-optimised files on Microsoft Planetary Computer, window reads | 250 m | 2001 to now | Free and open (NASA) |
| `modis_myd11a2` | Land surface temperature by day and night, every 8 days (`data/modis.py`) | MODIS Aqua MYD11A2 v061, same service | 1 km | 2003–2024 (later years are biased by the satellite's drift) | Free and open (NASA) |
| `esa_cci_lc` | Yearly land cover with rainfed and irrigated cropland (`data/cci.py`) | ESA CCI v2.0.7 and Copernicus C3S v2.1.1 on Microsoft Planetary Computer, window reads | 300 m | 1992–2020 | Free with attribution |
| Copernicus DEM 90 m | Elevation where the 30 m model has no tiles: Azerbaijan, Armenia and their borders (`data/elevation.py`); results say so | AWS Open Data | 90 m | Static | Copernicus DEM licence |
| `soilgrids` | Clay, sand, silt, pH, organic carbon, nitrogen and other soil properties by depth (`data/soil.py`) | ISRIC SoilGrids 2.0, tiles on ISRIC's server | 250 m | Static | CC BY 4.0 |
| JRC surface water, yearly | Permanent and seasonal water of each year (`data/surface_water.py`) | JRC Global Surface Water v1.4, window reads | 30 m | 1984–2021 | Free with attribution |
| `jrc_flood_hazard` | River flood depth for return periods of 10 to 500 years, permanent water (`data/flood.py`) | JRC CEMS-GloFAS v2.1; a copy on Source Cooperative when JRC's server is closed | 90 m | Published 2024 | ODbL 1.0 |
| `gem_pga_475` | Expected earthquake shaking: 10% chance in 50 years, on rock (`data/quakes.py`) | GEM Global Seismic Hazard Map 2023.1, Zenodo | About 5 km | 2023 | CC BY-NC-SA 4.0 |
| `usgs_earthquakes` | Past earthquakes (`data/quakes.py`) | USGS ComCat API | Points | To now | Public domain |
| `worldpop`, `worldpop_under_5`, `worldpop_age_5_14`, `worldpop_women_15_49`, `worldpop_age_65_plus` | People per cell, everyone or an age / sex group | WorldPop API v3 (`POST /raster`, cut to the area; groups and pyramids from `/groups`, `/agesex`, `/batch`, `/trend`); without a key 1,000 requests a day and areas up to 100,000 km² (`WORLDPOP_API_KEY` raises them) | 100 m | 2015–2030, yearly | CC BY 4.0 |
| `ghsl_pop`, `ghsl_smod`, `ghsl_built` | Residents per cell, degree of urbanisation (8 classes), built-up surface | GHSL R2023A (JRC): zipped Mollweide tiles downloaded once per area into `DATA_DIR/ghsl/` (no partial reads on JRC's server), read inside the zip; population resampled with sum | 100 m, 1 km, 100 m | 1975–2030, every 5 years | CC BY 4.0 |
| `map_tt_cities`, `map_tt_health_motor`, `map_tt_health_walk` | Travel time (minutes) to cities of 50,000+, to health care by car or on foot | Malaria Atlas Project WCS, cut to the area | ~1 km | 2015, 2019 | CC BY 4.0 |

A year-specific local override, `DATA_DIR/datasets/<id>/<ISO3>_<year>.tif`, replaces one period
of a multi-year dataset (used by tests).

### How project layers are clipped

For a project, GEIDA serves its own tile route
(`/api/projects/<code>/satellite/<id>/xyz/<z>/<x>/<y>.png`): tiles wholly inside the area
of influence are redirected to TiTiler, tiles on the boundary are masked by GEIDA, and
tiles outside are returned empty. Downloads are cut by TiTiler in the local UTM zone at
native resolution, with GEIDA setting the nodata value and the area mask.

## Planned: data kept in our own cloud storage

Some open data can't be read by area where it is published: it comes as whole-world files, or its server is slow or limited.
GEIDA will keep a prepared copy (cloud-optimised GeoTIFF) in its own cloud storage and read it over HTTPS like the other
sources. Not in use yet. The first three:

| Data | Source | Resolution | For |
|---|---|---|---|
| Climate projections | World Bank Climate Knowledge Portal (CMIP6) | 25 km | Climate profile and outlook |
| Total water storage | GRACE and GRACE-FO, University of Texas CSR | About 120 km | Water storage trend of the region |
| Drought indices (SPI, SPEI) | Copernicus Global Drought Observatory, ERA5-Drought | 5 km, 25 km | Drought |

## OpenStreetMap

OpenStreetMap (OSM) is the source of the infrastructure analyses, and of the facilities, roads and rivers used in others.

| Aspect | How GEIDA does it |
|---|---|
| Source | Geofabrik country extracts (`.osm.pbf`), downloaded once into `DATA_DIR/osm/` |
| Region choice | The smallest Geofabrik region that contains the area; never a continent. An area crossing a border uses the country containing its centre and is flagged *partial* |
| Reading | GDAL's OSM driver, cut per area into a GeoPackage under `DATA_DIR/osm/<region>/<snapshot>/`. Lakes, and power, rail, telecom and pipeline networks looked for far around an area, are read once for the whole country (one to three minutes) |
| Themes | 22 layers (schools, health, buildings, roads, water points, power, rail, telecoms, pipelines, …) defined in `geida_static_data/OSM_Taxonomy/osm_taxonomy.yaml` |
| Reproducibility | The extract's snapshot date is read from its header and stored with every run |
| Fallback | The live Overpass API, if no extract can be used (`OSM_SOURCE=overpass` forces it) |
| Licence | ODbL: credit "© OpenStreetMap contributors" on every map and table |

To refresh a country, delete its `.osm.pbf`; the next run downloads the current extract.

## Lists of airports, seaports and power plants

Three worldwide lists add what one country's OpenStreetMap extract can't give: sites across the border, scheduled flights and
plant capacity (`apps/analysis/data/sites.py`). Each is one file, kept in `DATA_DIR/sites/` and read again every 90 days; if that
fails, the copy at hand is used.

| List | Content | Licence |
|---|---|---|
| OurAirports | About 48,000 airports in use, with size, scheduled flights and IATA code | Public domain |
| World Bank, Global International Ports | 856 international seaports | CC BY 4.0 |
| WRI Global Power Plant Database v1.3 | 35,000 power plants of 1 MW or more, up to 2021 | CC BY 4.0 |

## Administrative boundaries

GADM 4.1, levels 0–3, loaded into the `AdminUnit` table by `seed` (dataset `gadm` in
`REFERENCE_DATA_DIR/catalog.json`) from GeoPackages in `geida_static_data/Admin_Boundaries/`
(not in git, about 4.5 GB). GADM is free for
non-commercial use; its use at IsDB is an open licensing question.

## Reference data files

In `REFERENCE_DATA_DIR` (outside the repository), except the last one:

| File | Content |
|---|---|
| `IsDB_CRI_Library/isdb_cri_2025_seed.csv` | The 77 IsDB Core Result Indicators (2025 list) |
| `IsDB_Member_Countries/isdb_member_countries.geojson` | Outlines of the 57 IsDB member countries |
| `OSM_Taxonomy/osm_taxonomy.yaml` | OSM tag rules for the 22 themed layers |
| `backend/analyses/categories.yaml` | Analysis categories |

## Local overrides

A file in `DATA_DIR/datasets/<dataset id>/<ISO3>.tif` (or `.geojson`) replaces the
downloaded data for that country, for example an official facility list. Datasets are
registered in `backend/apps/analysis/data/registry.py`.
