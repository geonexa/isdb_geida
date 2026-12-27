# Changelog

All notable changes to GEIDA, newest first. Each release is identified by its date.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): changes are
grouped as **Added**, **Changed**, **Fixed**, **Removed** and **Security**.

Releases that need action from administrators have an [Update note](updates/index.md).
How to add an entry: [Maintaining the documentation](development/documentation.md#recording-a-change).

## Unreleased

Changes merged but not yet deployed go here, then move under a dated heading at release.

## 2026-12-27

### Added
- People added in `/admin` get an **invitation email** with a link to choose their own password. Administrators no longer set one
  for them, and can add any email.
- **Allowed email domains** in `/admin`: administrators choose which organisations can register, without a restart.
- **Change decision** on accepted or rejected evidence: it goes back to *proposed*, and the Activity log records it.
- Evidence cards name the analysis and have a **View result** button, in place of the project stage and the run number.
- An **i** button beside *Under review* on a project, and beside *Waiting for a reviewer* on evidence, explains what happens next.
- Documentation: a **Tool demo** section that follows the Moroto example from the project form to the report and explains every field.
- **Projects list**: the location under the country, a column with the date the project was created, and every column sorts from its heading
  (select it again to reverse the order).

### Changed
- The reviewer's comment on a returned project shows on its **Overview** only, no longer above the edit form.
- **Registration is for IsDB and Expo City Dubai emails only** (`@isdb.org`, `@expocitydubai.ae`), until
  administrators add others. Existing active accounts with other emails keep working; those never verified can no longer be
  verified by email.

## 2026-12-22 (night)

### Added
- A second **case study** (`/case-studies/karabakh-canal`): which farmland along the Karabakh irrigation canal in Azerbaijan runs
  short of water in summer. It is an example only, not related to an actual project; the Moroto one
  and its two PDF reports now say the same.

### Changed
- Documentation brought up to date with the platform: the hidden Data Catalog, the user guide and case studies, who can run
  analyses, GEIDA's own Toolbox tools, the second worker, every analysis and data source, the `seed` options and the tests.

### Fixed
- On phones, tables with four or more columns in the guide and case studies now show the heading of the last column.

## 2026-12-22 (evening)

### Added
- **Case studies** (Knowledge Hub > Case studies, `/case-studies`): the first one follows a project team in Moroto, Uganda,
  from the need to the concept note: schools, health care, an access road, possible sites, maps and reports.
- **User guide** at `/guide` (Knowledge Hub > User guide), open to everyone: ten topics in plain language with screenshots
  and a search. The old address `/user-guide` leads to it. Its text is in `frontend/src/features/guide/content.ts`.
- **Home** in the main menu.

### Fixed
- The owner of a project under review or published sees **Run** again for analyses and Toolbox tools. The server already
  allowed it; only the page hid it.
- **Buffer** in the Toolbox gave broken shapes with missing land for long winding lines such as roads. GEIDA now has its own
  buffer: distances in metres, attributes kept, and an option to join overlapping zones.

## 2026-12-22

Update note: [2026-12-22](updates/2026-12-22.md).

### Added
- Two analyses in **Climate and natural hazards**:
    - **Flood hazard** (JRC, 90 m): depth of river floods from the 10-year to the 500-year flood and how often each place floods,
      with the people, cropland, built-up land, roads, schools and health facilities in flooded land.
      When JRC's server is closed, the same files are read from their copy on Source Cooperative.
    - **Earthquake hazard** (GEM, USGS): expected shaking and the people in each class, and past earthquakes in and around the area.
- **Zonal statistics on the server**, in the Toolbox and in Analytics (**Processing > Raster > Zonal statistics**): mean, sum, minimum,
  maximum, standard deviation, cells, median and percentiles of a raster per polygon, or the area of each class for land cover.
  Works on Data Catalog layers, results, files and layers of the Analytics map, also very large rasters; shows progress, can be
  stopped, and colours the map by the first statistic.
- **Manage Plugins** is back in Analytics, with four plugins approved for GEIDA: NetCDF Loader, KML / KMZ Import, Overpass Turbo
  and Plot Sampling. Other plugins, .zip files and web addresses are refused.
- Four analyses complete **Infrastructure and services**:
    - **Public facilities** (OpenStreetMap): government offices, police and courts, post and community facilities, markets,
      banks and places of worship, all of them or one group.
    - **Railways, airports and seaports** (OpenStreetMap, OurAirports, World Bank): what lies in and around the area, and the
      nearest railway, station, airport with scheduled flights and international seaport, also across the border.
    - **Power grid and power plants** (OpenStreetMap, WRI Global Power Plant Database): lines by voltage, substations, plants by
      fuel and capacity, distance to each, and the land and settlements close to a line.
    - **Telecoms, water and pipelines** (OpenStreetMap): telecom towers, water and wastewater works, pipelines by content.
- Three analyses replace the layers that could only be viewed:
    - **Seasonal profile and anomaly** (MODIS, 250 m, 2001 to now): NDVI or EVI of a chosen year and period against normal
      years, the profile through the year, the vegetation condition and the rank among the years.
    - **Heat (land surface temperature)** (MODIS, 1 km, 2003 to 2024): by day or night, against normal years, per month.
      2025 and 2026 aren't offered: the satellite passes too late in the day by then, and the land looks cooler than it is.
    - **Cropland and irrigated area** (ESA CCI / Copernicus land cover, 300 m, 1992 to 2020): rainfed and irrigated cropland
      per year, and what was gained and lost.
- Two analyses complete **Terrain and site conditions**:
    - **Soil properties** (SoilGrids 2.0, 250 m): soil texture, pH and organic carbon at three depths, the carbon
      stock, clay, sand, silt, nutrient-holding capacity, nitrogen, bulk density and stones, and how certain each is.
    - **Terrain profile**: elevation, climb and gradient along a line, with the sections steeper than a limit.
- **One drawing toolbox** for every map, with pin, line, polygon, rectangle and circle; each page offers the tools it needs.
    - Used for the project area (Draw, and Point + buffer), the points and lines analyses ask for, and the area in the
      Data Catalog.
    - Points can be dragged, added on a side or removed (double-click); undo, redo and delete; the size is shown while drawing.
    - An area can have several shapes; shapes that overlap are joined.
    - WaPOR time series can use an area drawn on the map (`polygon` parameters, for any analysis).
- **Satellite image animation** is an analysis in **Monitoring and impact**, in every phase: it plays Esri Wayback images of
  the area through time. The planned **Baseline snapshot** is removed.
- Map layouts offer two logos: **GEIDA logo** (the IsDB and GEIDA pair used in the tool, now the default) and
  **IsDB logo**. Saved layouts that still have the old default get the pair; a logo chosen after that is kept.
- Pointing at the terrain profile's chart marks the same place on the line, in the workspace and in web reports.
- Results that reach beyond the project area zoom the map out to show all of them, in the workspace and in reports.
- Elevation now covers Azerbaijan, Armenia and their borders with Iran, Türkiye and Georgia, where the 30 m data
  isn't published: the 90 m version is used there, and terrain results say so.
- **Water resources**: six new analyses.
    - **Rivers and water bodies**: where rivers, streams, canals, lakes, reservoirs and ponds are, in and around the area
      (OpenStreetMap), plus water seen by satellite that isn't mapped there.
    - **Precipitation**: rain monthly (one year, a map per month), annual (one year) or as an annual average.
    - **Evapotranspiration**: a chosen product (all water used, transpiration, evaporation or interception)
      with the same choices.
    - **ET deficit and water stress**: how much of the atmosphere's water demand is met, on all land or cropland.
    - **Water productivity and gap**: biomass per m³ of water, a local target, and what reaching it could bring.
    - **Surface water occurrence and change**: permanent and seasonal water for every year from 1984 to 2021 (JRC).
- Run forms can ask for months or years the data has. WaPOR analyses offer 2018 to two months ago.
- Every analysis asks for years with a dropdown of the years its data has, instead of a typed number: biomass, land cover and
  its change, forest loss, vegetation indices, population and its change, access to services, travel time, site suitability.
  The years follow the chosen data (WorldPop yearly, GHSL every 5 years; WorldCover 2020 and 2021).
- **Site suitability** lists, for each site, the conditions that less than half of it meets, and leaves out open water
  (lakes and rivers) unless you choose to keep it.

### Fixed
- Phones and tablets: the Projects list fits the screen; the Map layout window can be closed and used; tables open from the bottom
  of the screen; a **Map** button leads back to the map; the image date no longer covers Layers; larger buttons for touch.
- A server's maintenance page is no longer saved as population data (GHSL).
- Reports: "Add analyses" stays open while you pick analyses, and closes when the report is generated.
- The open analysis categories stay open after a refresh, on going back from a result and in shared links; the browser's Back
  button returns from a result to the list.
- The open Toolbox view, category, tool and result, the open report, and the map's position and zoom on a project page also
  survive a refresh and go with shared links; Back returns from a tool or report to its list.
- **Site suitability**: a road, school or other place just outside the area now counts when it is the nearest one.
  Distances near the edge could be several km too long.
- **Site suitability**: decimals can be typed in the conditions; the run stops with a message when OpenStreetMap can't be
  read, instead of treating every place as more than 10 km away.
- Population density is no longer too low along the right and bottom edges of the area (Site suitability, Population).
- **Buildings and settlement density** failed where more than 60,000 buildings are mapped (a large city); the density map is
  now shown without the single buildings.
- **Health facilities**: health centres, clinics and health posts tagged as hospitals get the type in their name.
- **Schools**: the level is read from the name when it isn't mapped (in Kampala, unknown levels drop from 59% to 26%).
- A school, health or public facility mapped twice, as a point and as a building, counts once. The maps of schools and
  health facilities are coloured by type.
- **Road network** shows no paved share where no surface is mapped, instead of 0%, and names the densest unit correctly.
- **Area profile** lists layers under Settlements, Services, Transport, Water and Power; water points had no heading.
- OpenStreetMap: water works, water towers and tanks drawn as outlines are read, not only those drawn as points.

### Changed
- Not listed in the Analyses tab for now: **Field boundaries**, and the planned Landslide susceptibility, Drought indicators and
  Climate profile.
- Reports: the web report has a white header with only the title and subtitle (project code, country, date and author are at the
  top of its Overview tab) and GEIDA's basemap button on the map, without the globe; the PDF has a full-page photo cover with the title, and the logos on white below. The area map moved
  to the project chapter, the date and author to the contents page. PDF pages have no header text, and the
  annex has a clearer disclaimer. Versions already generated keep their look.
- Analytics no longer lists seven raster tools that couldn't run there (reproject, resample, clip by mask, polygonize, contour,
  interpolate, mosaic). The Toolbox has them.
- The Toolbox no longer accepts .vrt uploads (they can point at other files on the server) or lists SoilGrids, which never
  worked there: use the results of Soil properties.
- Server: new worker service `geida-worker-heavy` for zonal statistics, new Python package `exactextract`.
- Every analysis names its data products in the list, also those it reads directly (WaPOR, JRC, Sentinel-2).
- Analyses are listed from simple to advanced in each category (order in `analyses/categories.yaml`), not by name.
- The "Data only" tag and the view-only layers (cropland, irrigation, NDVI, land surface temperature) are gone from the
  analyses list: every item is an analysis. The layers are still in the Data Catalog. WaPOR time series (0.2.0) picks months instead of whole years and
  weights pixels on the border by the part inside. Relative soil moisture was shown 100 times too low; it is now in %.
- Water balance, water accounting summary, water points and runoff estimate are no longer planned analyses.
- Biomass maps are coloured over the values found in the area, not always 0 to 25,000 kg/ha.
- Per-field statistics, and cropland and urban expansion, are no longer planned analyses.
- Built-up area and growth, and bridges and river crossings, are no longer planned analyses. Infrastructure and services is in
  a fixed order: overview, buildings, schools, health, public facilities, roads, transport hubs, power, utilities.
- Electrification, relative wealth and poverty, subnational development indicators, and census indicators are no longer planned analyses.
- Lakes larger than the area (from OpenStreetMap) keep their whole shape; they used to be lost when the area was cut out.
- Reports write years in tables and settings as 2024, not 2,024; map captions give the resolution of the data; tables of
  changes below zero no longer get a bar chart.
- **Terrain and site conditions reviewed** (elevation profile, slope, aspect, hillshade, contours; all 0.2.0). Runs
  made before this keep their old results until they are run again.
    - Elevation profile: "Number of elevation bands" is now **Group elevation by** (automatic ranges, or every 10 to
      500 m); the table, chart and map legend use the same ranges.
    - Slope: figures, classes and the steep limit all follow the chosen unit (degrees or percent), and the map is
      coloured by the classes in the table.
    - Aspect: the sunnier side follows the hemisphere; flat areas say so instead of naming a direction.
    - Hillshade: the legend is in words. Contours: automatic intervals of at least 5 m; click a line for its height.
    - Sea is left out of land figures, small sites no longer show 0 km², and tables say how much of the area lies
      outside the country's administrative units.
- Landforms and ruggedness, and viewshed, are no longer planned analyses.
- Chart text in the analysis panel is larger, and a run's settings are listed in the order of its form.
- Run forms no longer repeat the data sources or mention caching; run settings show the form's labels.
- Project map: with results shown, the area of influence is an outline only, so colours match the legend; thin lines
  and small points are easier to click.

### Added
- **Web report as an interactive project dashboard** (`apps/reports/dashboard.py`, `dashboard.html`, `dashboard.js`,
  `dashboard.css`): a large map with every map layer of the report's analyses (layer list by category and analysis,
  opacity, legend, feature details, basemap, globe), an Overview tab (area, key figures, summary, project facts), an
  Analyses tab (per analysis: show on map, figures, interactive charts, bar charts, sortable and filterable tables
  with CSV download) and a Results tab (indicators, baseline, target, evidence). The PDF is unchanged and keeps the
  full text. Raster overlays are resampled to Web Mercator so they line up exactly; the page is self-contained, so
  versions and share links work on their own. Preview uses the dashboard too.
- **Project location from coordinates in Excel imports.** The GEIDA template has `Latitude`, `Longitude` and
  `Area radius (km)` columns (several sites separated by `;`); the submission form export reads latitude and
  longitude columns and coordinates written in its answers (including plain "2.5345, 34.6543"). The area of
  influence becomes a circle around each site (5 km by default), ticked by default in the preview; a boundary
  file still wins. The preview flags unequal or out-of-range coordinates as errors and warns about sites outside
  the project's country (often swapped latitude and longitude). The sites are kept as the project's location
  points: a **Project location** layer in Analytics and for analyses (`/api/projects/<code>/layers/location/`)
  and a Toolbox input, e.g. to buffer them.
- **How to import projects** guide on the Import page: sources, coordinates or boundary zip, checking and importing.
- **WaPOR time series** analysis (Water resources, `backend/analyses/water/wapor_series/`): any FAO WaPOR v3 level 1
  layer (precipitation, reference and actual evapotranspiration, transpiration, evaporation, interception, net
  primary production, total biomass production, gross and net biomass water productivity, relative soil moisture)
  per dekad, month or year, as the publication allows, for a point picked on the map (pixel value) or for polygons
  (the area of influence, its administrative units, or one of the project's polygon layers: mean per polygon).
  Outputs a chart, tables, a CSV, the mean map of the period and the trend per year (Sen's slope, Mann-Kendall).
  Reads only the window it needs from FAO's COGs, cached (`apps/analysis/data/wapor.py`); trend test in
  `apps/analysis/ops/timeseries.py`.
- Analysis framework: `layer` parameters (pick one of the project's vector layers, filtered by geometry), `when`
  rules that show a parameter or offer a choice only with other values, and `chart` outputs drawn in run results
  and in reports. Project layers now carry their geometry (polygon, line, point) for analysis results too.
- **Time series player for project layers with several dates** (`TimeSeries` in
  `frontend/src/features/projects/workspace/satellite.tsx`): from and to dates, slider, play and pause, step,
  speed and loop, the current date on the map. The map swaps periods without flashing (the new period loads above
  the old one, `ProjectMap.tsx`) and loads the next two frames in the background.
- **Project reports** (`backend/apps/reports/`, `frontend/src/features/projects/workspace/ReportsTab.tsx`): a
  **Reports** tab in the project workspace. Pick finished analysis runs and what each shows (figures, maps,
  tables, summary, method), add a summary and notes, then generate numbered versions in the background: a PDF
  (WeasyPrint, A4, cover, contents with page numbers, running header and footer) and a web report (same content,
  contents bar, Download PDF). Maps are SVG drawn on the server (Esri basemap, raster previews, vectors, area of
  influence, legend, scale bar, north arrow); bar charts come from class tables. Versions are frozen copies.
  Share links (7/30/90 days or no end date, revocable) open the latest version without signing in. New conda
  packages `weasyprint` and `brotli-python`, pip `markdown`; migration `reports.0001`. Maps use Esri satellite
  imagery by default (Light basemap as the option); the cover map has a globe locator (as the print layout's
  overview) with the country highlighted and a marker at the project area.
  The web report's maps are interactive (Leaflet 1.9.4, BSD-2, embedded in the page from
  `backend/apps/reports/static/reports/vendor/leaflet/`; `imap.js`): pan and zoom, basemap switch, layer and
  area toggles, opacity, feature details on click, full screen, reset view. Raster results reuse the image of the
  static map; vectors are embedded as simplified GeoJSON (merged by legend class when very large). PDFs open in a
  browser tab instead of downloading.
- **Project layers in Analytics** (`frontend/gis/apps/web/src/components/panels/GeidaProjectLayers.tsx`,
  `backend/apps/projects/project_layers.py`): the Analytics Layers panel has a project picker that lists the
  project's area of influence, analysis run outputs and Toolbox outputs; each can be added to the map as a
  normal GeoLibre layer for further analysis. New endpoints `GET /api/projects/<code>/layers/` and
  `/layers/area/` (sign-in and project access required). `/analytics?project=<code>` opens a project directly.
- **Analytics side panels styled like the project workspace**: a 76 px rail with the icon above its label and a
  green edge on the open entry (Layers now above Browser), a Layers panel that opens at 440 px (as the project
  side panel; narrower on small windows) and can be dragged wider, up to 720 px, for long layer names; Browser (and Comments) open at the
  same width, bold panel title and square GEIDA controls.
- **Raster colours in Analytics**: project rasters added from the Layers panel now show their analysis colours
  instead of grey. Classified rasters (suitability, land cover, slope classes…) come as a one-byte GeoTIFF with
  the legend's colour table and class names, keeping the class values; continuous rasters keep their values and
  use the built-in colour map closest to the legend, stretched to its min and max. New endpoint
  `GET /api/projects/<code>/layers/<id>/raster/` (style in the `X-GEIDA-Style` header). Toolbox raster results
  now keep their legend (`legend_spec`); older ones get one worked out from their values.
- **One copy per project layer in Analytics**: a project layer already on the map shows **Added** and isn't
  added again (also on quick repeated clicks); clicking it (it reads **Remove** on hover) takes it off the map.
- **GeoLibre credit in Analytics**: the status bar ends with "Built on GeoLibre · MIT licence", linking to the
  GeoLibre repository (Qiusheng Wu and contributors).
- **Site suitability** (`backend/analyses/planning/suitability/`, Site selection and planning): users set their
  own conditions in the run form (slope, elevation, land cover classes, rainfall, ETa, biomass, surface water,
  tree cover, population density, travel time, distance to roads / rivers / places / power lines / schools /
  health facilities), each with limits or classes, a weight and an optional must-have. Every 30 m cell gets a
  score (weighted share of conditions met); outputs: suitability classes and score maps, suitable land per admin
  unit, the area meeting each condition, and the largest suitable sites as polygons. New `criteria` parameter
  type with its editor in the run form. Earth Map's suitability builder was used as reference.
- **Server Toolbox with saved results** (`backend/apps/toolbox/`, `frontend/src/features/toolbox/`): 186
  vector and raster tools in 16 categories (overlay, geometry, measurement, attributes, grids, spatial
  statistics, networks, raster statistics, raster calculation, reclassify and mask, conversion, distance,
  neighbourhood, interpolation, classification, visibility), run on the server with the GeoLibre engine
  (`geolibre-cli.wasm` under wasmtime) plus GEIDA's own **Zonal statistics by polygon** and **Dissolve**.
  Inputs: area and admin units, Data Catalog rasters, OSM layers, analysis results, earlier Toolbox results
  and uploaded files (new **Files** view). Every run is saved (`ToolRun`); results show on the map, download as
  GeoPackage / GeoJSON / GeoTIFF / CSV, chain into other tools, can be renamed and deleted (one or several).
  Forms are built from the engine's manifests, with GEIDA's corrections; raster inputs are aligned to a common
  grid; each run is stopped after `TOOLBOX_TIME_LIMIT` (600 s). **Needs `pip install wasmtime` and
  `python manage.py migrate`** (toolbox 0001). Guide: `docs/introduction/toolbox.md`.
- **Delete analysis runs**: the person who started a run, or a reviewer, can delete it once finished, from the
  run (bin icon) or several at once (**Select** in the runs list). Files and proposed / rejected evidence go
  with it; runs with accepted evidence are kept. Deletions are recorded in the Activity log.
- **Analyses documentation** (`docs/analyses/`): one page per category describing every analysis (question,
  input data, settings, workflow, method, outputs, data sources and licences, limitations), generated from the
  manifests and `METHOD.md` files by `python manage.py document_analyses` (`--check` for CI). `METHOD.md` added
  for the five infrastructure analyses.
- Run results: the data sources sit behind **Show data sources (N)**, next to **Show run log**, one line per
  dataset with its years as ranges.
- `ctx.scratch(name)`: a temporary folder for intermediate files, deleted when the run ends.
- **Map export layouts kept in the user's account** (`apps/projects/map_layouts.py`, models `MapLayout`,
  `MapTemplate`, `MapSettings`): the last layout of each project, saved templates and the export
  resolution follow signed-in users to any computer or browser. Layouts this browser kept before
  are moved into the account the first time the export dialog opens. Users not signed in keep them
  in the browser. Other display preferences (basemap, layer styles, panels) stay in the browser.
  **Needs `python manage.py migrate`** (projects 0003); JSON request bodies may now be up to 10 MB
  (`DATA_UPLOAD_MAX_MEMORY_SIZE`).
- **Catchment from a point** (`backend/analyses/water/catchment/`): pick a dam, intake or crossing
  on the map; the outlet moves onto the nearest stream and the catchment is traced with
  WhiteboxTools, enlarging the elevation clip until it fits (up to 25,000 km²). Profile: area and
  share in the area of influence, elevation, slope, longest flow path, Kirpich time of
  concentration, streams by order; map of the catchment, its streams and the outlet. Elevation
  data only.
- `ctx.raster(..., bbox=, res=)`: read a raster input for any lon/lat box and set the run grid's
  resolution.
- `point` parameter type for analyses: the run form picks the point on the project map (each
  click moves the marker; longitude, latitude can also be typed); the API checks it lies within
  10 km of the area of influence; `ctx.point(name)` in `run.py`. For the coming catchment analysis.
- **Stream network and order** (`backend/analyses/water/stream_network/`): streams derived from the
  Copernicus 30 m DEM with WhiteboxTools (depressions breached, D8 flow, streams from a chosen
  upstream area, Strahler order): km per order, drainage density per admin unit, OSM waterways for
  comparison, streams map by order. First hydrology analysis (plan: `docs/planning/hydrology-plan.md`).
- **Sub-catchments in the area** (`backend/analyses/water/sub_basins/`): drainage units cut at stream
  confluences (WhiteboxTools Subbasins, small units merged downstream), with area, slope, elevation
  range and drained area at each outlet, and the points where streams leave the area for good.
- WhiteboxTools as the hydrology engine (`apps/analysis/engines/whitebox.py`, `ops/hydro.py`, cached
  flow per DEM clip); `whitebox` in `requirements.txt`, optional `WHITEBOX_DIR`. Benchmarked against
  GRASS GIS (same results, about 25 times faster, no separate install).
- **People and socio-economics analyses** (`backend/analyses/people/`): Population and density
  and Population change (GHSL GHS-POP R2023A, 100 m, epochs 1975–2030), Settlements and
  urbanisation (GHS-SMOD degree of urbanisation + OSM named places), Access to services
  (people by straight-line distance to OSM schools, health facilities, markets, water points or
  roads) and Travel time to cities and health care (Malaria Atlas Project, population-weighted).
  Each with METHOD.md and tests. Plan: `docs/planning/people-plan.md`.
- New data access `apps/analysis/data/people.py` (GHSL tiles cached in `DATA_DIR/ghsl/`, MAP WCS),
  `apps/analysis/ops/people.py`, and per-dataset resampling (`sum` for counts) in catalogue clips.
- **WorldPop is the main population source** (WorldPop API v3, Global2 R2025A, 100 m, every year
  2015–2030): Population and density adds age and sex (under 5, school age, youth, working age,
  women 15–49, 65+, the age pyramid) for the area and per unit; Population change gives any two
  years and a year-by-year table; Access to services and Travel time can count an age / sex group
  (e.g. school-age children within 2 km of a school). GHSL stays for years before 2015, settlement
  types and as a fallback when the WorldPop API is unavailable. Settings `WORLDPOP_API_URL`,
  `WORLDPOP_API_KEY` (optional).
- **Place search on every project map**: a search button below fullscreen opens a search box; admin
  units (GADM, our database) are suggested while typing, Enter also searches towns and other places
  (Nominatim via `GET /api/geoportal/search/`, cached; settings `GEOCODER_URL`, `GEOCODER_USER_AGENT`).
  Choosing a result zooms the map to it.
- **Land, vegetation and agriculture analyses** (`backend/analyses/land/`): Land cover
  composition (ESA WorldCover or Esri / Impact Observatory yearly maps), Land cover change
  (Esri yearly maps, 2017–2023: transitions, gains and losses), Vegetation indices (NDVI, EVI,
  SAVI, NDMI from a cloud-masked Sentinel-2 median composite for a chosen year and season),
  Biomass production (FAO WaPOR v3 L1, global 300 m; totals, cropland mean, change against another year), Forest
  cover and loss (Hansen Global Forest Change v1.12, loss per year) and Field boundaries (Fields
  of The World 2nd edition: counts, size classes, density grid). Each with METHOD.md and tests.
  Plan: `docs/planning/land-vegetation-plan.md`.
- New analysis data sources read in place: Esri annual land cover (Planetary Computer), Hansen
  forest change tiles, Fields of The World GeoParquet, Sentinel-2 L2A scenes
  (`apps/analysis/data/land.py`, `sentinel2.py`); class-map helpers `apps/analysis/ops/landcover.py`;
  `ctx.record_dataset()`; year-specific local overrides (`<ISO3>_<year>.tif`) and
  `open_min` legends.
- `libgdal-arrow-parquet` in `backend/environment.yml` (GDAL's GeoParquet driver), needed by
  Field boundaries. Existing environments: `conda env update -f backend/environment.yml`.

### Removed
- The planned **Exposure to hazards**: each hazard analysis counts what is exposed itself.
- Five planned entries in **Site selection and planning** (Solar and wind resource, Service gaps, Candidate sites, Off-grid
  candidates, Alternatives comparison); Site suitability lists the sites it finds.
- The browser-side Toolbox engine (`features/toolbox/engine.js`, `render.ts`, the processing worker, the
  `public/vendor` copy and `scripts/copy-engine.mjs`, about 31 MB downloaded by users) and the Toolbox list in
  the Geo-Portal config (`toolbox`, `clippable`, `tool_count`). Terrain and hydrology tools left the Toolbox:
  the matching analyses do the same job, saved.
- The old `worldpop_2020` dataset (WorldPop 2020 country files) and the parked `school_access` and
  `area_baseline` modules that used it; Population, Access to services, Slope and Land cover replace them.

### Changed
- **Registration steps**: the verification code is checked when **Verify email** is clicked, not as soon as the sixth digit is typed. Registering an email that already has an account shows a message with a link to sign in.
- **Analyst role removed**: it gave nothing beyond User. Roles are User, Reviewer, Staff and Administrator; anyone in the old `GEIDA analysts` group becomes a User (migration `projects/0006`).
- **Who sees a published project**: the last onboarding step asks, **Shared with GEIDA users** (default, as before) or **Private** (owner, reviewers, administrators). Changed later from the project's ⋮ menu or the administration, and kept in the project history. Label and filter in the project list. New migration `projects/0005`.
- **Administration (`/admin/`) in GEIDA's look**: same logos, font, colours and sign-in page; side menu by subject; an overview page with projects waiting for review, new users and failed analyses. Every table is there, including indicators, documents, report versions and admin activity. Users have one role (User, Reviewer, Staff, Administrator) and actions to change it, activate, deactivate and send a password reset. Records GEIDA writes itself (runs, history, activity) are read-only. A project's status can only move forward with its identity fields and area, and the change is kept in its history. New migrations change names only.
- **Account security**: the verification code is only ever in the email (removed from the page, the API and the session, in development too: read it in the runserver console). Password guesses, registrations, codes and reset emails are limited, on `/admin/` too (`apps/accounts/limits.py`, counters in Redis). An account deactivated by an administrator can't be reactivated with a code. Registering again replaces an unverified account, and earlier codes stop working. Links after sign-in stay on GEIDA.
- **Account emails restyled**: the verification code and password reset emails have an HTML design with the IsDB and GEIDA logos (one 17 KB image inside the message, nothing to download), clearer text and a plain-text version (`apps/accounts/emails.py`, `templates/accounts/email/`). Needs Django 6.0 or later.
- **Account forms show progress**: sign in, create account, verify email and password reset show a spinner and "Signing in…", "Creating account…" while they run, and send one request however often the button is clicked.
- **Analytics needs sign-in**, like Projects: visitors opening `/analytics` go to the sign-in page and come back afterwards.
- **Project onboarding text**: shorter, clearer introductions on all five steps.
- **Data Catalog page hidden**: removed from the navbar and home page; `/geoportal` opens Projects. Its layers are in each project's Analyses tab (code kept; `HIDDEN` in `apps/core/modules.py`).
- **No limits on runs**: the caps of 5 analysis runs and 4 Toolbox runs at once per project are removed; runs wait in the worker queue.
- **Analytics page trimmed** (GeoLibre's UI profile in `frontend/gis/apps/web/public/deployment.json`, locked so
  users can't undo it): US and France data portals, PostgreSQL, SQL Server and Iceberg, the Mapbox, ArcGIS and
  Cesium engines, visual effects and demos (weather, sun, flight simulator, God's eye view, spinning globe, route
  animation), field collection, GPS tracking, offline basemap, Share, Comments, Earth Engine, the AI Providers,
  Geocoding and Cloud Storage settings, and Help's Website, GitHub, Feedback, Diagnostics and Check for Updates are
  removed. The Browser panel lists only global services (OpenStreetMap, Sentinel-2 cloudless, GEBCO) and no
  Databases section. Review of every item: `docs/planning/analytics-toolbar-review.md` Also removed:
  everything that asks for an API key, token or outside account or opens another site (AI Assistant, GeoAgent,
  Street View, Mapillary, ArcGIS Portal, NASA Earthaccess, Hugging Face, Cesium Ion, geocoding and routing,
  Google Maps / Earth links, Wikipedia "What's here", the project Gallery, Environment Variables, Manage Plugins,
  keyed basemaps and the Basemaps API keys page, the Diagnostics badge). The Command Palette follows the same
  hidden lists. About describes GEIDA Analytics and credits GeoLibre (no version, update check or links).
- **Analyses tab**: the "Ready only" filter is removed; each analysis still shows whether it is ready.
- **Project header actions in a ⋮ menu**: Edit, Submit for review, Return, Publish and Delete draft moved from
  buttons under the title to a menu at the end of the code and status line, leaving more room for the tabs' content.
- **Project Analyses tab without the Data layers view**: Data Catalog layers that no built analysis uses yet are
  shown inside the planned analysis they belong to, marked "Data only" (e.g. WaPOR ETa, transpiration,
  evaporation and interception in Evapotranspiration; RET in ET deficit; rainfall in Precipitation), with the
  same switch, period and GeoTIFF download. Layers used by built analyses (elevation, slope, hillshade, land
  cover, WaPOR L1 biomass, field boundaries, population) and WaPOR L2 are no longer offered on the project page.
  Mapping in `apps/geoportal/project_rs.py` (`ANALYSIS_LAYERS`).
- **Projects are for signed-in users only.** Visitors no longer see published projects: the project list, project
  pages and every project API (runs, files, evidence, Toolbox, map layouts) ask them to sign in, and the project
  pages redirect to sign-in and back. Signed-in users still see all published projects.
- **Seeding is one pipeline with one catalogue.** `REFERENCE_DATA_DIR/catalog.json` (outside the
  repository, default `geida_static_data/` next to it) lists every dataset: CRI library, member
  countries, OSM taxonomy, GADM, HydroATLAS; the analysis registry is a built-in step. One command, `manage.py seed`
  (`list`, `--only`, `--path`, `--countries`, `--force`, `--dry-run`), loads each dataset as its
  catalogue's `load` block says and records every step in the new `reference.ReferenceDataset`
  table. Large datasets load once and are skipped while unchanged. `backend/data/` and
  `backend/scripts/` are gone: the runtime cache moved to `DATA_DIR` (default `.cache/` in the
  repository), and `prepare_gadm.py` to `apps/reference/prepare/`. `seed --boundaries`
  is replaced by `seed` / `seed --only gadm`; `load_admin_units` reads from
  `REFERENCE_DATA_DIR/Admin_Boundaries/`.
- **Development uses PostgreSQL + PostGIS**, like production; SQLite / SpatiaLite support is
  removed (settings, the SpatiaLite WKB workaround in `apps/core`, `SPATIALITE_LIBRARY_PATH`,
  `DATABASE_NAME`, `libspatialite` in `environment.yml`). Development defaults: database `geida`
  on localhost as your own user (Postgres.app). Setup: `createdb geida`, `CREATE EXTENSION postgis`,
  `migrate`. Existing SQLite data can be moved with `dumpdata` / `loaddata` (admin units reloaded
  with `load_admin_units`).
- Analyses read catalogue rasters at their **native resolution** (30 m for the Copernicus DEM,
  10 m WorldCover, 300 m WaPOR L1) straight from the source COGs with GDAL (range reads, mosaic,
  cut and reprojection in one step), instead of a TiTiler picture capped at about 9 million
  pixels (which gave about 60 m on large areas). WaPOR scale factors are applied; very large areas
  (over 150 million pixels) are read coarser and the log says so. Cached clips from before are
  refreshed automatically.
- Raster legends show **value ranges** (e.g. 1,500–2,000 m), each with the colour at its middle,
  instead of single values; "and above" only where values go beyond the legend's maximum.
- Analysis backend restructured (no change in behaviour): analyses now live in
  `backend/analyses/<category>/<id>/` (was `backend/modules/<id>/`; the five existing ones are
  in `infrastructure/`, ids unchanged so past runs and evidence still open). The framework in
  `backend/apps/analysis/` is split into `core/` (registry, runner, errors, environment check),
  `data/` (datasets, OSM), `ops/` (raster, vector, inventory) and `render/` (map previews).
  The registry checks that each manifest's category matches its folder and that analysis ids
  are unique. Setting `MODULES_DIR` is now `ANALYSES_DIR`.
- Analyses → *Runs in this phase*: compact one-line rows (status, analysis, run number and
  date, a thin progress bar while running), newest first; the latest five are shown with
  *Show all*, and status filters (All, Done, Running, Failed) appear once there are more.
- Analyses are grouped in **eight broad categories** (terrain and site conditions; water resources;
  land, vegetation and agriculture; climate and natural hazards; people and socio-economics;
  infrastructure and services; site selection and planning; monitoring and impact). The 66
  analyses in the catalogue plan are listed as **Planned** under their category, each in the
  phases it serves (`backend/analyses/planned.yaml`, served as `planned` by
  `GET /api/analysis/modules/`). The five existing modules now sit in *Infrastructure and services*.
- The processing **Toolbox** moved from the Data Catalog to the project workspace, as its own
  tab after Analyses. It runs on the area of influence (no drawing needed); results go onto the
  project map and the Layers panel (opacity, legend, download, remove), with rasters shown cut
  to the area. The Data Catalog is now for browsing, inspecting and visualising data only.
  Code: `frontend/src/features/toolbox/` (engine, view, GeoTIFF rendering for MapLibre).
- Analyses → Analysis modules: each category is a collapsible section showing its module count
  (and how many are ready), replacing the category chips; *Recommended for this project*
  stays open and a search opens every section with matches.
- Deployment: the server copy lives at `/home/ecduser/isdb_geida` (was `geida_platform_react`
  in the docs and unit files). geida.terrawatch.net moves from the old template app
  (`isdb-geida`, `runserver` on :8011 in a screen) to this stack: Apache serves the React
  build, Gunicorn (`geida-api`, 127.0.0.1:8012) and Celery (`geida-worker`) run under systemd.
  On terrawatch the Apache site file is `geida-platform.conf`.
- Project workspace: the project bar above the map (code, status, title, actions) moved
  into the top of the side panel, so the map uses the full height of the page.
- The footer shows the GEIDA logo in place of the "GEIDA" text.
- The project Data catalog tab is merged into Analyses, which now has two views:
  *Analysis modules* and *Data layers* (the catalogue's rasters by section, cut to the area).
  The phase is picked first; each phase lists its own modules and data layers (a data
  layer's optional `phases` list in the catalogue; default all phases).
- Map export: overview maps draw the country boundary, and can show the province/region
  that holds the area instead of the whole country.
- Map export: new **Globe** overview: an orthographic globe centred on the project country,
  the country highlighted, a graticule and a marker for the project area, drawn as vectors.
  World outlines come from `GET /api/boundaries/world/` (GADM level 0, simplified, cached). Overview maps
  have a **Style** choice, *Globe (3D)* (the default, also for layouts saved earlier) or
  *2D map* (country, region or around the main map).

### Fixed
- **Administration**: the title no longer covers the search box on tables without an Add button; evidence, map layouts
  and map templates with empty details can be saved; pages carry the same names as the menu; a changed stylesheet is
  fetched at once. Deleting a run, Toolbox file, report or project now also deletes its files, from the administration too.
- **Water analyses started at the same moment could fail** ("Failed to parse config_file.json"): runs shared one
  WhiteboxTools settings file. Each run now uses its own temporary copy of the program, and flow files kept for reuse
  are moved into place only when complete. The system's temporary folder must allow executables.
- Analytics: the Layers and Browser labels in the left icon bar showed upside down in some browsers; they now sit upright under the icon in every browser (rotation removed from the markup, not only overridden in CSS).
- Project header: the ⋮ actions menu sat inside a paragraph (invalid HTML, a console warning).
- Analytics: GeoLibre's `deployment.json` and `admin-profile.json` were fetched from the site root instead of
  `/gis-assets/`, so they were never applied (`frontend/vite.config.ts` now rewrites the cast form of
  `import.meta.env.BASE_URL` too).
- Analytics: zooming in on the Esri basemaps (Satellite, Streets, Light, Dark) showed grey "Map data not yet
  available" tiles; the tile URLs now ask Esri for empty tiles instead (`blankTile=false`), as on project maps.
- Hydrology analyses: a failed WhiteboxTools step was reported as a success (the `whitebox` package ignores the
  executable's exit code and, with verbose mode off, its output), so a run stopped later on a missing file such
  as `streams.shp`. Each step now checks the exit code and the run's error quotes WhiteboxTools' message.
- Two runs needing the same dataset clip at once (e.g. a double-clicked Run; the worker runs several jobs)
  wrote the same temporary file and failed with "ZIPDecode: Decoding error". Temporary files are now unique
  per run, and a lock makes the second run wait and reuse the first one's clip (DEM and catalogue clips,
  Copernicus DEM / WorldCover tiles, Geofabrik extracts, people and land downloads, Toolbox engine).
- Catchment from a point (0.2.0): a point clicked beside a stream gave a tiny catchment without explanation
  (e.g. 0.3 km² for a slope 1.2 km from a 313 km² river). New **Snap to** setting: the nearest stream (as before)
  or the largest stream within the snapping distance (now up to 5 km). When the outlet drains under 1 km², the
  summary and profile warn that it isn't on a stream and say where the nearest and the biggest streams are.
- An analysis run interrupted while it was cutting a raster (e.g. the worker restarting) left an empty file in
  the data cache, and every later run on that area failed with "not recognized as being in a supported file
  format". Raster clips and downloads (catalogue layers, WorldPop, tiled datasets, field boundaries) are now
  written to a temporary name and renamed when complete, and a damaged cached clip is read again.
- Satellite and Streets basemaps showed grey "Map data not yet available" tiles when zoomed in past Esri's
  imagery (zoom 17–18 in many rural areas). The tile URLs now ask Esri for an error instead of a placeholder
  (`blankTile=false`), so the maps keep showing the last available imagery, enlarged.
- Hydrology analyses (Stream network, Sub-catchments, Catchment) kept WhiteboxTools' intermediate rasters in the
  run folder (up to 4.3 GB per run); they now go to a temporary folder. Existing runs were cleaned (14 GB to
  under 1 GB on the development machine).
- Population counts read onto a finer run grid (e.g. 30 m, set by the DEM) were repeated in every
  cell instead of shared between them; totals are now kept on any grid.
- The hydrology flow cache now follows the DEM file itself (size and date), so a replaced DEM is
  never matched to an old flow result.
- `seed --boundaries` on PostgreSQL: loading full-resolution countries (adm0) in batches of
  500 sent one INSERT larger than PostgreSQL's 1 GB message limit and the connection was
  dropped. `load_admin_units` now also flushes a batch at 64 MB of geometry.
- Frontend build on a fresh clone: `npm run build` failed the type-check ("Cannot find module
  '@geolibre/embed'") because the package's `dist/` is git-ignored and was never built.
  `scripts/predev.mjs` now compiles it (always on build, when missing in dev).
- Data Catalog: the IsDB member countries layer (on by default) now draws; its file path
  pointed to a location the server doesn't serve.

### Added
- **Terrain analyses** (Preparation), on the Copernicus DEM GLO-30 in the area's UTM zone:
  **Slope and slope classes** (mean slope, steep share, six classes, per unit; degrees or
  percent), **Aspect** (eight directions and flat, main direction, south-facing share),
  **Hillshade and relief** (sun direction and height, vertical exaggeration; local relief per
  unit) and **Contours** (chosen or automatic interval, index contours, optional smoothing;
  map layer and GeoPackage). All five Terrain analyses read one cached DEM clip, so after the
  first run the others take seconds. Toolkit: `apps/analysis/ops/terrain.py`.
- Analysis framework, step 2 (data layer and raster outputs): the layer catalogue moved to
  `apps/analysis/data/catalog.py` and is shared by the Data Catalog and analyses; every layer
  with COGs behind it (elevation, WaPOR ET / precipitation / biomass / water productivity,
  land cover, surface water) is an analysis dataset, clipped to the area through the same
  service or from a local file. `ctx.raster()` reads inputs onto one UTM grid per run;
  `ctx.cached()` stores derived products; `ctx.add_raster()` produces a cloud-optimised
  GeoTIFF, a map preview, legend and statistics, shown on the project map and downloadable.
- First raster analysis: **Elevation profile** (Terrain, Preparation): lowest, mean and highest
  elevation, area by elevation band, per admin unit, and an elevation map (Copernicus DEM GLO-30).
- Analysis framework, step 1: a manifest schema (pydantic; errors name the file and field;
  a broken analysis is left out instead of breaking the catalogue); a check after every run
  that the declared outputs were produced; `limits.max_area_km2` and `requires` (engines)
  shown as *not available*; developer commands `new_analysis` (scaffold from
  `analyses/_template/`, prefilled from the planned list), `check_analyses` (with `--env`)
  and `run_analysis` (run without the queue); per-analysis tests with `AnalysisTestCase`,
  found by `manage.py test`. New dependency: pydantic.
- Documentation is published to GitHub Pages (<https://geonexa.github.io/isdb_geida/>) by the
  `Docs` GitHub Actions workflow on every push to `main` that changes the docs.
- **Field boundaries (Fields of The World, 2nd Edition)** in the Data Catalog (Agriculture)
  and in the project's Data layers: about 1.24 billion field polygons from Sentinel-2,
  yearly 2017–2025, CC BY 4.0. Read in the browser straight from the PMTiles archives on
  Source Cooperative (new catalogue kind `pmtiles`): field density (% of land in fields,
  on the Fields of The World app's magenta-to-green ramp) up to zoom 8, field polygons
  from zoom 9. On the project map the Layers panel
  adds a *minimum score* filter. Fields are drawn in full (not cut to the area) and have no
  GeoTIFF download.
- Layer display settings in the map's Layers panel: opacity for every layer; palette,
  reverse and value range for continuous data layers (`cmap` and `range` on the project
  tile endpoints); colour or palette, size and outline for analysis outputs; area outline
  and fill. Kept per project in the browser. (The basemap is picked with the button at the
  bottom left of the map; it has no row in the Layers panel.)

## 2026-11-09

### Added
- Documentation site (MkDocs, Material theme) in `docs/`: introduction, architecture,
  setup, deployment, development guides, changelog and update notes.
  [Update note](updates/2026-11-09.md)

### Changed
- Navbar shows the IsDB logo and the new GEIDA logo. The Terra and Expo City Dubai logos
  moved to the footer, on the left, as "Powered by".
- The documentation site uses the GEIDA logo.

## 2026-11-06

### Added
- View-only catalogue layers from open map services: NASA GIBS (NDVI, land surface
  temperature, GPW population), Terrascope (WorldCereal 2021), Esri (10 m land cover
  2017–2025, World Imagery Wayback). Marked "View only": no clip, download or analysis.
- Terrascope and terrestris services draw WorldCover, the DEM and hillshade below the
  zoom levels where the COG layers start.
- FAO WaPOR v3 layers: transpiration, evaporation, interception, reference ET, global
  biomass, gross and net biomass water productivity.

### Changed
- Raster layers are served as cloud-optimised GeoTIFFs read where their producers host
  them, drawn and cut by TiTiler (`TITILER_URL`).
  [Update note](updates/2026-11-06.md)
- ESA WorldCereal is offered as a view-only layer.

## 2026-11-05

### Changed
- The separate Indicators page was removed; indicators live in the project's Results tab.

## 2026-11-04

### Added
- Vector analysis helpers (`apps/analysis/vector.py`) on shapely 2, with distances and
  areas in an equal-area projection centred on each project area.
- Analysis categories as data (`backend/modules/categories.yaml`); the Analyses tab groups
  modules by category with filter chips.
- Vector run outputs drawn as points, lines or polygons, coloured by class or step.
- Analysis modules `area_profile`, `health_inventory` and `road_network`.
- Shared inventory outputs (`apps/analysis/inventory.py`).

### Changed
- `schools_inventory` 0.2 and `buildings` 0.2 use OpenStreetMap only, computed with
  vector operations.
- Raster modules (`area_baseline`, `terrain`, `school_access`) parked in
  `backend/modules/_parked/`; their past runs and evidence stay viewable.

## 2026-11-03

### Added
- Map layout editor for map export: maps with graticule and overview, legend, scale bar,
  north arrow, colour bar, text with fields, pictures, shapes; templates and saved
  templates; snapping; undo; SVG, PNG and PDF up to 600 dpi.
- Themed confirmation dialog and toasts, replacing the browser's `confirm` and `alert`.
- GDAL/PROJ start-up check (`geida.E001`) and a conda-forge-only `environment.yml`.

### Removed
- The GeoLibre print-engine bridge used by the first map export (superseded by the
  layout editor).

## 2026-11-02

### Added
- OpenStreetMap data layer: Geofabrik country extracts read with GDAL, per-area cache, tag
  taxonomy as data (`seeds/data/osm_taxonomy.yaml`, 16 layers), snapshot date per run,
  Overpass fallback.
- Project workspace map: basemaps shared with the Data Catalog, satellite layers clipped
  to the area of influence with GeoTIFF download, first map export.
- Idempotent `manage.py seed` command for reference data.

### Changed
- Repository restructured into `backend/`, `frontend/`, `docs/`, `deploy/`, with
  git-ignored `local/` and `cred/`. Settings split into base, development and production.
  [Update note](updates/2026-11-02.md)
- Conda environment renamed from `geida-react` to `geida`.

### Fixed
- An area crossing a national border no longer downloads a continent-sized OSM extract;
  the country containing the area's centre is used and the run is flagged *partial*.

## 2026-11-01

### Changed
- The GeoLibre GIS workspace is part of the GEIDA web app, mounted at `/analytics` (one
  Vite build, no iframe), with styles scoped between GEIDA and GeoLibre.

## October 2026

### Added
- React frontend and Django API split; Data Catalog (Geo-Portal) at `/geoportal`.
- Project onboarding: wizard, bulk import, submission-form import, CRI library (77
  indicators), review workflow (submit, publish, return with comment).
- GADM administrative boundaries, levels 0–3.
- Analysis module system: manifests and registry, availability per project, Celery +
  Redis queue, evidence accept/reject, open-data fetchers.
