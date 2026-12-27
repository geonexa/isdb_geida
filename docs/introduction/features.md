# Features

This page describes what each part of GEIDA does today. The [Changelog](../changelog.md)
records when each feature arrived.

## Projects

### Onboarding

A project can enter GEIDA three ways:

| Route | How | Use when |
|---|---|---|
| **Wizard** | `/projects/new`, step by step | One project at a time |
| **Bulk import** | `/projects/import`: download the Excel template, fill it, upload, preview row errors, commit | Many projects from a portfolio list |
| **Submission form** | Upload IsDB's Project Data Submission Form | The project team already filled the form |

The wizard collects:

1. **Identity**: project code, title, country, sector, cycle stage, dates, regional hub.
2. **Area of influence**, by one of four methods: upload a file (GeoJSON, KML/KMZ,
   GeoPackage, GML or a zipped Shapefile), draw it (polygons, rectangles or circles), pick administrative units, or place a
   point with a buffer. Geometries are validated, repaired where possible, reprojected to
   WGS 84 and their area computed. Problems are reported, never silently fixed.
3. **Themes and components**.
4. **Results Framework**: indicators at impact, outcome and output level, each with an
   optional CRI code, baseline, target and geospatial role.
5. **Documents**: links to the project's documents (for example on SharePoint).

A duplicate project code updates the existing record instead of creating a second one.

### Review

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Review: owner submits
    Review --> Published: reviewer publishes
    Review --> Draft: reviewer returns with a comment
    Published --> [*]
```

The owner can run analyses and Toolbox tools, review evidence and make reports in every status; only the project record
locks when it is submitted.

- **Draft**: visible to the owner and reviewers only.
- **Under review**: waiting in the review queue (`/projects/review`).
- **Published**: visible to every signed-in user, or only to the owner and reviewers when the owner
  chose **Private** (asked in the last onboarding step; changed later from the project's ⋮ menu). Projects are never shown to visitors who are not
  signed in: project pages send them to sign in first.

Every action is recorded in the project's Activity log.

## Project workspace

`/projects/<code>` combines one persistent map with a side panel chosen from a rail. The top
of the side panel always shows the project's code, status and title, with a ⋮ menu of the workflow actions
(edit, submit, return, publish, delete) the user is allowed:

| Tab | What it shows |
|---|---|
| **Overview** | Key facts, area of influence, project details |
| **Results** | The Results Framework and the evidence attached to each indicator |
| **Analyses** | First the project phase (preparation, implementation, completion), then the catalogue for that phase in collapsible category sections (recommended modules open first; a search opens every section with matches), with past runs and their outputs. Analyses with data for several dates ask for the time step (for example monthly, annual or annual average) and the period; WaPOR data is offered from 2018 to two months ago. Every item is an analysis: no data layer is listed on its own, its values are used by the analyses (for example MODIS in Seasonal profile and anomaly and in Heat, ESA CCI land cover in Cropland and irrigated area). **Satellite image animation** (Monitoring and impact, every phase) plays Esri Wayback images of the area through time: choose the first and last date, drag the slider or press Play (0.5 to 3 s per frame, loop on or off); each frame stays until its tiles have loaded, the next two frames load in the background, and the map shows the current date |
| **Toolbox** | 186 vector and raster processing tools (buffer, clip, intersect, dissolve, zonal statistics, reclassify, raster to polygons, distances, interpolation…; GeoLibre engine, plus GEIDA's own buffer, dissolve and zonal statistics) run on the server on the project's layers: area and admin units, Data Catalog rasters, OpenStreetMap layers, analysis results, earlier Toolbox results and uploaded files. Every run is saved; results can be shown on the map, downloaded (GeoPackage, GeoJSON, GeoTIFF, CSV), used as inputs, renamed and deleted. See [Toolbox](toolbox.md) |
| **Evidence** | Values proposed by analyses, to accept or reject; **Change decision** lets you decide again |
| **Reports** | Reports built from the project's analyses, generated as a PDF and a web report, shared by link. See [Project reports](#project-reports) |
| **Documents** | Links to the project's documents |
| **Activity** | The history of the project record |

The map has a Layers panel listing every layer on it (run outputs, data layers, area of
influence, basemap). Each has a legend and display settings: opacity for all; palette
(optionally reversed) and value range for continuous data layers, redrawn by the tile
server; colour or palette, size and outline for analysis outputs; outline and fill for the
area; basemap on or off and the map background colour. Settings are kept per project in
the browser, and the map export's legend and colour bar follow them. The map also has a
basemap picker shared with the rest of the platform, a **place search** button below fullscreen (admin units
suggested while typing; Enter also searches towns and other places with OpenStreetMap's Nominatim, through
GEIDA's server; choosing a result zooms to it) and a **map export** button. Every project map (project
list, the new-project steps, the project page) has the search button.

### Map export

The map export opens a layout editor: a page on which maps, legends, scale bars, north
arrows, colour bars, text (with fields such as the project title), pictures (the IsDB
logo) and shapes are placed and styled freely. Overview maps come in two styles: a
globe locator with the country highlighted (the default), or a 2D map of the project's
country or its province/region (from the administrative boundaries) with the boundary drawn
and the main map's extent marked. Templates give a starting layout; your own
layouts can be saved as templates (up to 20). Signed-in users' layouts, templates and export
resolution are kept in their account, so they are the same on any computer or browser; without
signing in they stay in the browser. Output is SVG, PNG or PDF at up to 600 dpi.

### Project reports

The **Reports** tab turns finished analysis runs into a report to download or share:

1. **New report**: a title, an optional subtitle (e.g. "Annex to the PPRR") and a summary in your own words.
2. **Add analyses**: the project's finished runs, grouped by category, newest first. For each one, choose what
   it shows (key figures, each map, each table, the run's summary, the method in full) and add a note; reorder
   them with the arrows. A ticked run starts with its figures, first map, first table and summary.
3. **Options**: the project section (facts, components, area, Results Framework with accepted GEIDA evidence),
   the annex (data sources and notes) and the map basemap (Esri satellite imagery, the default, or Light, clean in print). The cover map
   carries a globe locator with the country highlighted and the project area marked.
4. **Preview** opens the report as it would be generated now; **Generate** builds a numbered **version** in the
   background (usually 10–60 seconds): a PDF and a web report.

A report has a cover (IsDB and GEIDA logos, title, project, area map), contents with page numbers, a summary with
key figures and one line per analysis, the project section, one section per analysis (question, note, key
figures, maps with legend, scale bar and north arrow, bar charts from class tables, tables, how it was done,
data, run number and settings, optionally the method) and the annex: this is the **PDF**, the full document.

The **web report is an interactive project dashboard**, kept short: the text stays in the PDF.

- **Map** (most of the screen) with **every map layer of the report's analyses**, all outputs, not only those chosen
  for the PDF. A layer list grouped by category and analysis turns each layer on or off, with an opacity slider.
  A legend shows the layers on the map; clicking a feature shows its details. Also a satellite or light basemap,
  the area of influence, and a globe locator.
- **Overview tab:** the area of influence, the number of analyses and layers, the report summary, key figures
  (click one to open its analysis), analyses by category, and the project's facts and components.
- **Analyses tab:** one card per analysis, filterable by category, with **Show on map**, the summary line, all its
  figures, **charts** (a hover readout per period; click a series name to hide it), bar charts from class tables,
  and **tables** that sort by column, filter by text and download as CSV (up to 500 rows), and the data used.
- **Results tab:** the project's indicators with CRI, baseline, target and accepted evidence.
- **Full report (PDF)** button. On phones the map comes first, then the layers (folded) and the tabs.

Everything is built into one page (Leaflet, data and raster images), so a version or a share link works on its
own; very large vector layers are simplified, or merged by legend class, to keep the page light. Versions
generated before 15 Dec 2026 keep their earlier web page.

A version never changes: figures, maps and texts are copied when it is generated, so deleting or re-running an
analysis doesn't change it. **Share** (the report's author or a reviewer) creates a link that opens the latest
version without signing in, for 7, 30 or 90 days or without an end date; it can be copied or revoked. Deleting
a report removes its versions and stops its link. The project's owner and reviewers create and generate
reports; everyone who can open the project can read them.

## Analyses

An analysis is a **module**: a folder with a manifest and a Python script (see
[Analysis modules](../architecture/analysis-modules.md)). Analyses are grouped in eight
broad categories. Each analysis is tagged with the project phases it serves (preparation /
PPRR, implementation / PIASR, completion / PCR), and the Analyses tab lists only the current
phase's analyses. Analyses not built yet are listed as **Planned** (`backend/analyses/planned.yaml`).

| Category | Question | Modules today |
|---|---|---|
| Terrain and site conditions | What is the physical setting of the site? | `elevation_profile`, `hillshade`, `slope`, `aspect`, `contours`, `terrain_profile`, `soil_properties` |
| Water resources | Catchments, rivers, surface water, rainfall, evapotranspiration, water productivity | `water_bodies`, `surface_water`, `precipitation`, `evapotranspiration`, `et_deficit`, `water_productivity`, `wapor_series`, `catchment`, `sub_basins`, `stream_network` |
| Land, vegetation and agriculture | Land cover, vegetation, crops, forests | `land_cover`, `land_cover_change`, `forest_loss`, `vegetation_indices`, `vegetation_anomaly`, `biomass`, `cropland_irrigation` |
| Climate and natural hazards | River floods, earthquakes, heat, and what is exposed | `flood_hazard`, `earthquake`, `heat` |
| People and socio-economics | Population, settlements, access, wealth | `population`, `population_change`, `settlements`, `service_access`, `travel_time` |
| Infrastructure and services | Buildings, schools, health, public facilities, transport, power, utilities | `area_profile`, `buildings`, `schools_inventory`, `health_inventory`, `public_facilities`, `road_network`, `transport_hubs`, `power_grid`, `utility_networks` |
| Site selection and planning | Suitability, candidate sites, service gaps | `suitability` |
| Monitoring and impact | Change since baseline, progress, before / after | Satellite image animation; analyses planned |

Each module is marked **ready**, **needs data** or **not available** for a project, so
staff see before running it whether the data exist. Runs are queued and executed by a
background worker; the page updates while a run is in progress. Outputs are map layers,
tables (downloadable as CSV), metrics and a summary paragraph; the data sources and the run log
open on request under the results. Some analyses take a **point picked on the map** (e.g. the
outlet of Catchment from a point): the run form turns the map into a picker, and the point can
also be typed.

The person who started a run, or a reviewer, can **delete** it once it has finished (one at a
time, or several with **Select**). Its files and any proposed or rejected evidence go with it;
runs with accepted evidence are kept until that decision is changed, since that evidence is the project's record. Deletions
are recorded in the Activity log.

Every analysis is described in [Analyses](../analyses/index.md): question, input data,
settings, workflow, method, outputs and limitations.

## User guide and case studies

Both are in the **Knowledge Hub** menu and open without signing in.

- **User guide** (`/guide`): ten topics in plain language with screenshots and a search, from creating a project to reports
  and common problems. Each topic has its own address (`/guide/toolbox`).
- **Case studies** (`/case-studies`): GEIDA used on an example project. The first follows a project team in Moroto,
  Uganda, from the need to the concept note, with its maps and reports to download.
  The second looks for the places that run short of water along the Karabakh irrigation canal in Azerbaijan. Both are
  examples and are not related to actual projects.

How to edit them: [Maintaining the documentation](../development/documentation.md#the-user-guide).

## Data Catalog (hidden)

The Data Catalog, a full-screen map for browsing and downloading layers without a project, is hidden for now: `/geoportal`
leads to Projects. Its code is kept (`frontend/src/features/geoportal/`), and its catalogue of layers and basemaps is in
use: the analyses, the Toolbox and every map read it. To show the page again, see the comments in
`frontend/src/app/router.tsx` and `backend/apps/core/modules.py`.

## Analytics

`/analytics` is the full GIS workspace (GeoLibre): add data from files and services,
style layers, run processing tools and models, and print maps. It is open to every
signed-in user.

**Project layers.** At the top of the Layers panel (first on the left rail; drag its edge to widen it), choose one of your projects: the panel lists its area of
influence, the map outputs of its finished analysis runs (rasters and vectors) and its Toolbox results, newest
first, with the run that made each one and its size. **Add** loads a layer into the Analytics map as an
ordinary layer (vectors as GeoJSON with the analysis colours, rasters as GeoTIFF with their values and the analysis colours: classified rasters with their exact legend colours, continuous ones with the closest built-in colour map), so every
Analytics tool, style and print option can use it, for example to combine the results of several analyses.
Each layer is added once: it then shows **Added**, and clicking it again removes it from the map.
Signing in is required, and only projects you can open are listed. The chosen project is remembered in the
browser; `/analytics?project=<code>` opens a project directly. Results made in Analytics are not saved back to
the project.

**Processing > Raster > Zonal statistics** is the exception: it runs on the GEIDA server on a project's rasters and polygons, or on layers
of the map, adds the result to the map and saves it with the project. **Settings > Manage Plugins** installs extra tools from a
short list approved for GEIDA (NetCDF, KML / KMZ, Overpass Turbo, plot sampling).

## Accounts

- Registration for people of approved organisations (at first IsDB and Expo City Dubai), with an emailed verification code.
  Administrators edit the list in `/admin`.
- Administrators add people with any other email in `/admin`; GEIDA emails them a link to choose their password.
- Limits on repeated sign-in attempts, new accounts and emails (see [Security](../architecture/security.md)).
- Sign-in with email or username; password reset by email.
- Roles are assigned by administrators in `/admin` (see [Users and roles](roles.md)).
