# GEIDA analyses

One folder per analysis, grouped by category. Adding an analysis = adding a folder;
the platform core doesn't change.

```
analyses/<category>/<id>/
  manifest.yaml   what the analysis is, needs and produces (see below)
  run.py          def run(ctx): ...   (ctx = apps.analysis.core.runner.RunContext)
```

- `<category>` is an id from `categories.yaml`; the manifest's `category` must match it.
- `<id>` is unique across all categories and never changes (runs and evidence use it).
- Folders starting with `_` are skipped (`_parked/`, `_template/`).
- New analysis: `python manage.py new_analysis <category> <id>` (from `_template/`);
  check with `check_analyses`, run with `run_analysis <id> --project <CODE>`, test with
  `python manage.py test analyses.<category>.<id>`.
- Documentation: write `METHOD.md` (method, data, outputs, limitations), then
  `python manage.py document_analyses` rewrites the analysis pages in `docs/analyses/`.
- Shared code: `apps.analysis.ops` (raster, vector, inventory), `apps.analysis.data`
  (datasets, OSM), `apps.analysis.render` (map previews), `apps.analysis.core.errors`
  (`AnalysisError` for messages shown to the user).

The platform reads the manifests (`python manage.py sync_modules`, also on every
module list request), lists modules by category and phase, checks per project whether
a module is **ready / needs data / not available**, builds the input form from
`parameters`, and surfaces a module first when the project's Results Framework
uses one of its CRI codes.

Runs are queued (`ModuleRun`) on Celery + Redis and executed by the worker
(`python manage.py run_worker`, a shortcut for `celery -A config worker`).

## Modules

Modules are grouped by the eight categories in `categories.yaml`, which also sets their order in the
Analyses tab; each manifest names one. Analyses not built yet are listed in `planned.yaml` (id, title,
question, category, phases) and show as "Planned" in the Analyses tab; a module with the same id
replaces its entry. Plan: `docs/planning/analysis-catalogue-plan.md`.

| category | analyses |
|---|---|
| `terrain` | `elevation_profile`, `hillshade`, `slope`, `aspect`, `contours`, `terrain_profile`, `soil_properties` |
| `water` | `water_bodies`, `surface_water`, `precipitation`, `evapotranspiration`, `et_deficit`, `water_productivity`, `wapor_series`, `catchment`, `sub_basins`, `stream_network` |
| `land` | `land_cover`, `land_cover_change`, `forest_loss`, `vegetation_indices`, `vegetation_anomaly`, `biomass`, `cropland_irrigation`, `field_boundaries` (hidden) |
| `hazards` | `flood_hazard`, `earthquake`, `heat` |
| `people` | `population`, `population_change`, `settlements`, `service_access`, `travel_time` |
| `infrastructure` | `area_profile`, `buildings`, `schools_inventory`, `health_inventory`, `public_facilities`, `road_network`, `transport_hubs`, `power_grid`, `utility_networks` |
| `planning` | `suitability` |
| `monitoring` | none yet (planned) |

The question, data, settings and method of each are in `docs/analyses/`, written from the manifests and
`METHOD.md` files by `python manage.py document_analyses`.

**Parked** (`_parked/`): `terrain` (superseded by the terrain analyses). `area_baseline` and
`school_access` were removed (replaced by Population, Slope, Land cover and Access to services). Folders starting with `_` aren't read by the
registry, so parked modules leave the catalogue; their past runs and evidence stay
viewable. Their tests run from `apps/analysis/tests_parked.py` (skipped without rasterio).

Output `name`s must be unique within a module (the map uses them as layer ids); a
run with repeated names fails with a clear error.

## Manifest

Validated by the schema in `apps/analysis/core/manifest.py` (pydantic) when analyses load
and by `python manage.py check_analyses`; errors name the file and field, and a broken
analysis is left out of the catalogue instead of breaking it. Besides the fields below:
`requires: [gdal | grass | whitebox]` (marked *not available* where an engine is missing),
`limits: {max_area_km2: …}` (larger areas are *not available*), `queue: light | raster | heavy`,
`runtime`, and per output `optional: true` or a family name such as `layer_*`.
Every non-optional output must be produced by each run.

```yaml
id: school_reach               # = folder name (example)
version: 0.1.0
title: Population beyond walking distance of a school
question: How many people live more than 5 km from a school?
status: curated                # curated | experimental
# hidden: true                 # not listed, can't be started; earlier results still open
category: people               # an id from categories.yaml
themes: [education]
phases: [preparation, implementation, completion]
cri:
  - {code: "9.1", role: estimate}
inputs:
  required:
    - {name: schools, type: vector_point, default: osm_schools, label: Schools}
    - {name: population, type: raster, default: worldpop, label: Population}
parameters:
  - {name: threshold_m, type: number, default: 5000, min: 500, max: 50000, label: Distance threshold (m)}
outputs:
  - {type: table, name: per_zone}
citations: [OpenStreetMap, WorldPop R2025A]
```

`data` names the data `run.py` reads itself rather than through an input (WaPOR, JRC, Sentinel-2):
`data: [{title: "Precipitation (FAO WaPOR v3 L1, from CHIRPS)", resolution: about 5 km, citation: …}]`. The analysis card
shows it next to the inputs; every analysis must name at least one data product.

Parameter types: `number` (with `min` / `max`), `choice` (with `choices`), `text`, `boolean`,
`point`, `line`, `polygon`, `period` and `criteria`. A `point` is a location the user picks on the project map in the run form (each
click moves the marker; longitude, latitude can also be typed), stored as `[lon, lat]`. With
`default: null` it is required. It must lie inside the area of influence or within 10 km of it
(a dam or bridge just downstream). In `run.py`, `lon, lat = ctx.point("outlet")`. On the command
line: `--param outlet=34.25,2.31`. A `line` is drawn on the same map, one click per point (2 to 500), stored as
`[[lon, lat], …]` and read with `ctx.line(name)`; part of it must lie within 10 km of the area. A `polygon` is an area drawn there with the
drawing toolbox (polygons, rectangles, circles; several shapes make one area), stored as a GeoJSON MultiPolygon and read
with `ctx.polygon(name)`; the same 10 km rule applies.

A `period` is a month (`YYYY-MM`) or a year (`YYYY`) the data has. `source` says which data: `wapor` (2018 to two
months ago, complete years only; `apps/analysis/data/periods.py`), `jrc_water` (1984 to 2021), `cci_lc` (1992 to 2020), `modis`
(vegetation, 2001 to now) or `modis_aqua` (surface temperature, 2003 to 2024); also `sentinel2`, `lulc`, `worldcover`,
`hansen`, `worldpop` and `ghsl`. The form shows a dropdown of the years the data has; never ask for a year with a `number`.
`source_when: {ghsl: {population_dataset: [ghsl_pop]}}` takes another source while other parameters have those values, and
`optional: true` adds None (`ctx.period` returns None). `yearly: true` asks for
years only, `yearly_when: {step: [A, S]}` asks for years when another parameter has one of those values, and
`running_when` also offers the current year. `default` is `first`, `latest`, or a period. Read it with
`ctx.period("start")`.

A `criteria` parameter is a list of conditions the user builds in the run form (site suitability): it lists
the `layers` the conditions can use (`{id, label, kind: range | classes, unit, group, classes}`), and each
condition is `{layer, min, max, classes, weight, must}`. The run form shows an editor (layer, limits or
classes, weight, must-have); the API and `run.py` check it with `apps.analysis.core.manifest.parse_criteria`.
See `analyses/planning/suitability/`.

## ctx (what run.py gets)

| | |
|---|---|
| `ctx.params`, `ctx.area`, `ctx.area_geojson`, `ctx.area_km2`, `ctx.iso3`, `ctx.bbox(buffer_m)` | inputs |
| `ctx.point(name)` | a `point` parameter as `(lon, lat)`; a clear error if it is missing |
| `ctx.line(name)` | a `line` parameter as `[[lon, lat], …]`, drawn on the map in the run form |
| `ctx.dataset(name, bbox)` / `ctx.try_dataset(...)` | local file for a manifest input (downloaded and cached in `DATA_DIR/<dataset>/`) |
| `ctx.zones(level)` | admin units clipped to the area (GADM, from `apps.boundaries`) |
| `ctx.features(name, bbox)` / `ctx.try_features(...)` | a vector input as `vector.Layer` (geometry in metres, `ctx.frame`) |
| `ctx.vzones(level)` | `vector.Zones`: `assign()` features to units, `count()`, `measure()` km / km² per unit |
| `ctx.snapshot()` | OSM snapshot date(s) used so far, for summaries and evidence `reference_date` |
| `ctx.log()`, `ctx.progress(pct)` | shown live in the UI |
| `ctx.raster(name, year=None, buffer_m=0)` | a raster input clipped to the area as a `Raster` (float32, NaN = no data) on the **run grid**: the area's UTM zone, set by the first raster read; later rasters are resampled onto it. Catalogue layers (`elevation`, `eta`, `precipitation`, `landcover`, …) are read for `year`, at native resolution, straight from their COGs (GDAL range reads) |
| `ctx.grid`, `ctx.epsg`, `ctx.area_mask(raster)`, `ctx.area_in(epsg)`, `ctx.zone_masks(raster, level)` | the run grid, its UTM zone, the area (and admin units) as pixel masks or GeoJSON in that zone |
| `ctx.cached(name, parts, compute)` | a derived raster from the cache (`DATA_DIR/derived/`), or `compute()` it and store it; `parts` lists what it depends on |
| `ctx.add_raster(name, title, raster, legend=None, unit="")` | a raster result: values as a cloud-optimised GeoTIFF (download), a PNG preview on the map, legend (a dict, a file such as `legend.yaml`, or a ramp from the data) and statistics inside the area. Ramp legends are shown as value ranges with readable bounds; `open_max: true` adds a "max and above" row |
| `ctx.add_metric/add_table/add_image/add_vector/add_file`, `ctx.summary(text)` | results |
| `ctx.propose_evidence(cri, label, value, unit, role, caveats, reference_date)` | evidence records (users accept them; nothing is written into the Results Framework automatically) |
| `raise AnalysisError("…")` | clear failure message for the user (`apps.analysis.core.errors`) |

Helpers: `apps/analysis/ops/grid.py` (`Raster`, `Grid`, `read`, `write`, `reproject`),
`apps/analysis/render/legend.py` (ramp and classes legends, colours),
`apps/analysis/ops/vector.py` (shapely 2: equal-area projection around the area,
zone assignment, nearest, distance bands, lengths, density grid, GeoJSON/CSV writers)
and `apps/analysis/ops/inventory.py` (the standard outputs of a facility inventory).

### Vector styles

`ctx.add_vector(name, title, file, style)`; points, lines and polygons are all drawn.

| key | |
|---|---|
| `color`, `radius`, `width`, `opacity` | single colour; point radius, line width (px), polygon fill opacity |
| `property` + `classes: [{value, color, label, radius?, width?}]` | colour by a feature property's value (legend lists the classes) |
| `property` + `steps: [{from, color, label}]` | colour by a numeric property (lowest `from` first) |

## Datasets

Registered in `backend/apps/analysis/data/registry.py`:

- **Rasters**: every Data Catalog layer with files (`elevation`, `landcover`, `eta`, `biomass-global`, …), `copernicus_dem_30`,
  `esa_worldcover_2021`; land (`lulc_annual`, `hansen_*`, `ftw_fields_*`) and people (`worldpop`, `worldpop_<age group>`,
  `ghsl_pop`, `ghsl_smod`, `ghsl_built`, `map_tt_*`) datasets in `data/land.py` and `data/people.py`.
- **Soils**: `soilgrids` (`data/soil.py`). WaPOR series, surface water, floods, MODIS, earthquakes and site lists are read by
  their own modules in `data/` and named in the manifest's `data`.
- **OpenStreetMap**: one dataset per layer of `geida_static_data/OSM_Taxonomy/osm_taxonomy.yaml`, named
  `osm_<layer>`: `osm_schools`, `osm_health`, `osm_markets`, `osm_worship`,
  `osm_public_services`, `osm_finance`, `osm_buildings`, `osm_places`, `osm_roads`,
  `osm_paths`, `osm_railways`, `osm_waterways`, `osm_water_bodies`, `osm_water_points`,
  `osm_power_lines`, `osm_power_assets`, `osm_rail_stations`, `osm_rail_unused`, `osm_harbours`,
  `osm_telecoms`, `osm_water_utilities`, `osm_pipelines`. Polygon layers also have `osm_<layer>_points`
  (one point on each surface) for counting and distances.

OSM layers come from the Geofabrik extract for the project's country (downloaded once
to `DATA_DIR/osm/`, cut per area with GDAL, cached there too),
with the live Overpass API as fallback; see `apps/analysis/data/osm/`. The run records the
extract's snapshot date in its datasets list, so evidence names the exact OSM state.
To change what a layer contains, edit the taxonomy file, not module code.

Put a file in `DATA_DIR/datasets/<dataset id>/<ISO3>.tif` (or `.geojson`) to use
local data instead of downloading (e.g. the Moroto course data, or census-adjusted population).

Tests: `apps/analysis/tests.py` runs every catalogue module on a small offline fixture
(two admin units, local GeoJSON layers) and checks that per-unit numbers add up to the
area totals. Moroto acceptance values apply to the parked raster modules (C2.5).
