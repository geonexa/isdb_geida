# Analytics: zonal statistics on the server, and plugin installation

**Status:** steps 1 to 4 built on 22 Dec 2026 (not deployed); steps 5 (very large uploads) and 6 (raster by link) are open.
Approved plugins: NetCDF Loader, KML / KMZ Import, Overpass Turbo, Plot Sampling. Left out after reading their code: Zarr
Time Series Viewer and Contour Lines from DEM (no licence), Copernicus EMS (requests go through its author's own proxy).

## Goal

1. **Zonal statistics** of large rasters by polygon, computed on GEIDA's server, started from the Analytics page or a
   project's Toolbox.
2. **Plugin installation** back on the Analytics page.

## What exists

| Part | Today |
|---|---|
| Analytics › Processing › Raster › Zonal statistics | Can't run: it calls a separate GeoLibre Python service that GEIDA doesn't include |
| Project › Toolbox › Zonal statistics by polygon | Runs on the server (`_zonal_statistics` in `backend/apps/toolbox/runner.py`), queued through Celery, saved with the project |
| Settings › Manage Plugins | In the code, hidden in `deployment.json` |

Limits of the Toolbox tool, from its code:

- It resamples the raster to the project's UTM zone first (nearest neighbour). That copies the whole file and can change
  sums, such as population.
- It reads each polygon's window into memory at once, so one country-size polygon on a fine raster can use up the memory.
- A cell counts only if its centre is inside, so a polygon smaller than a cell can get no value.
- First band only; no area per class for land cover.
- Uploads stop at 200 MB and travel in one request.
- Data Catalog layers are cut to the project area, even when the polygons reach further.

## Where it fits

One calculation, two places to start it. No new page.

```
Analytics › Processing › Zonal statistics ─┐
                                           ├─> /api/toolbox/ ─> worker ─> ops/zonal.py ─> result saved in the project
Project › Toolbox › Zonal statistics ──────┘
```

- **Analytics:** the menu item that can't run now opens a GEIDA form. The result is added to the map as a layer with a table.
- **Project Toolbox:** the same tool, improved. Results from either place are listed in both.
- **Analyses** can use `ops/zonal.py` later.
- An Analytics run belongs to the project chosen in the Layers panel, with the Toolbox's access rules (owner or reviewer runs).

## Zonal statistics

### Form

| Field | Choices |
|---|---|
| Raster | Data Catalog layer (with year), analysis or Toolbox result, uploaded file, raster on the Analytics map |
| Band | One, several or all |
| Polygons | Area of influence, admin units (level 1 to 3), analysis or Toolbox result, uploaded file, polygon layer or drawing on the Analytics map |
| Type of values | Measured values, or classes (suggested from the raster) |
| Statistics | Measured: count, mean, min, max, sum, standard deviation; median and percentiles if ticked (slower). Classes: area (km²) and share per class, most common class |
| Name | For the result |

### Result

- Polygons with the statistics as columns, coloured by the first one: map layer and GeoPackage.
- Table with CSV download. With several bands, one group of columns per band.
- The method used, and how many polygons lie partly or fully outside the raster.

### Method

- **exactextract** (0.3.0, a Linux build for Python 3.12 is available): cells on a polygon's edge count by the share inside,
  so small polygons get values too.
- The raster keeps its own grid; the polygons are reprojected to it instead.
- The raster is read in blocks, so memory use doesn't grow with file size.
- On a latitude/longitude raster, means and class areas are weighted by true cell area. Sums are not: population per cell is
  added as it is.

Tested on the development Mac with a made-up raster of 400 million cells (1.4 GB) and 100 polygons, no cell-area weighting:

| Statistics | Time |
|---|---|
| Count, mean, min, max, sum, standard deviation | 6 s |
| Median | 53 s |

The whole test, creating the raster included, peaked at 2.1 GB of memory. The median must keep the values, which is why it is
optional. The server hasn't been timed.

### Large rasters

1. **Data Catalog layers:** the server reads only the part under the polygons.
2. **Files already in the project:** used where they are, no copy.
3. **User files:** uploaded in small pieces that continue after a lost connection. The maximum becomes a server setting,
   proposed 5 GB, with a check of free disk space first.
4. **Raster by web link** (Cloud-Optimised GeoTIFF): last step, and only from sites an administrator approves. Otherwise
   anyone could make the server open internal addresses.

### Worker

- A separate queue with one process, so a long run doesn't block analyses (two at a time today). It needs a second service
  file on the server.
- A memory limit on that service, progress per polygon group, and a Cancel button.

## Plugins

### What changes

- **Settings › Manage Plugins** is shown again: browse, install, update, remove.
- GeoLibre's public list has 33 plugins. 27 fit our version (3.4.0); six need a newer one: EMBED-CD, EpidBot, SpatiaLite,
  US Weather, Map Hopper and Open Geo Service.
- A plugin is installed in the user's own browser, not for everyone.

### Safety

A plugin is outside code that runs inside GEIDA with the user's sign-in. It could read or change whatever that user can.
GeoLibre checks each file against the list's fingerprint, which shows it wasn't altered, not that it is safe.

Proposed: users install freely from a list **GEIDA approves**. The settings exist in `deployment.json`, no new code:

- `plugins.allowed`: the approved ids. This also covers `?plugin=` links.
- `plugins.sideload: false`: no installation from a web address or `.zip`.

First candidates, each tried and its code read before approval:

| Plugin | Use |
|---|---|
| NetCDF Loader | Climate grids |
| Zarr Time Series Viewer | Long time series |
| Copernicus EMS Rapid Mapping | Flood and disaster maps |
| KML / KMZ Import | Styled Google Earth files |
| Contour Lines from DEM | Contours |
| Overpass Turbo | OpenStreetMap downloads |
| Plot Sampling | Survey sample plots |

A plugin wanted for everyone can be included in GEIDA itself.

## Steps

| Step | Work | Done when |
|---|---|---|
| 1 | `ops/zonal.py`: measured values, classes, bands, true area | Tests match hand-calculated values; a large file stays under the memory limit |
| 2 | Toolbox tool uses it: new form fields, catalogue read under the polygons, separate queue, progress, cancel | Runs on real project data |
| 3 | Analytics form in place of the menu item; result added to the map; raster tools that can't run are hidden | Checked in the browser with catalogue, project and drawn polygons |
| 4 | Plugins: menu shown, approved list, candidates tried | Approved ones install; others are refused, by link too |
| 5 | Uploads in pieces, new size setting, disk check, clean-up of unfinished uploads | A multi-GB file uploads, also after a broken connection |
| 6 | Raster by web link from approved sites | Internal addresses are refused |

Steps 1 to 4 deliver both requests. Step 5 adds the user's own very large files.

## To decide

| Question | Proposed |
|---|---|
| Which plugins can users install? | Only those GEIDA approves |
| Must an Analytics run belong to a project? | Yes at first; a personal space without a project later if needed |
| Largest upload? | 5 GB, after checking the server's free disk space |

## On the server, when deployed

Needs the user's go-ahead: install `exactextract`, add the second worker service (sudo), check disk and memory.
