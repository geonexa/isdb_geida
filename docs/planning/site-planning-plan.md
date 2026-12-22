# Site selection and planning: analysis plan

Status: Site suitability finalized (2026-12-22). The three analyses below are proposed, not built.
Category `planning` in `backend/analyses/planning/`. All are for preparation (PPRR).

## 1. How they fit together

| Question | Analysis | State |
|---|---|---|
| Where in the area is the land suitable? | Site suitability (`suitability`) | Built |
| Is this site good, and which of my sites is best? | **Site check and comparison** (`site_check`) | Proposed, 1st |
| Where should new schools, clinics or water points go? | **Best places for new facilities** (`facility_siting`) | Proposed, 2nd |
| Which way should a road, pipeline or power line go? | **Best route** (`best_route`) | Proposed, 3rd |

## 2. Site check and comparison

The user draws one or more sites (up to 10) and gets one table, a column per site.

- **Input**: polygons drawn on the map, and the distance around a site that counts as "nearby" (default 1 km).
  Later: take the sites found by a Site suitability run.
- **Result per site**:
  - Land: size, mean and steepest slope, elevation, land cover shares.
  - Constraints: share in the 100-year flood zone and its depth, share in or distance to a protected area, open
    water, forest.
  - People: people and buildings inside (possible resettlement) and nearby.
  - Access: distance to a road, power line, river, school and health facility.
- **Flags**: each finding is marked clear, check or problem, with the limits written in the method. No overall
  score: the user decides which finding matters most.
- **Map**: sites coloured by their number of problems, with the flood zone and protected areas.
- **Method**: exact area-weighted statistics per site and distances measured from the site's edge.
- **New data**: JRC flood maps and an OpenStreetMap layer for protected areas (section 5).

## 3. Best places for new facilities

- **Input**: facility type (school, health facility, water point, market), how many new ones (1–20), the service
  distance (default 5 km), the population source and year.
- **Result**: ranked locations with the people each one newly reaches, coverage before and after, and a curve of
  coverage by number of facilities (where one more adds little). Map: existing and proposed places, people still
  beyond reach.
- **Method**: people farther than the distance from an existing facility are the demand. Candidate places are
  populated cells, without open water or steep land. Each step picks the place that reaches the most people still
  unserved. This is the usual greedy method for maximum coverage: close to the best answer, not guaranteed to be it.
- **Limits**: straight-line distance, and facilities missing from OpenStreetMap look like a gap. Capacity isn't
  considered.
- **Not the same as** Access to services, which measures today's coverage and doesn't propose places.
- **New data**: none.

## 4. Best route

- **Input**: start and end on the map, what is built (road, pipeline, power line), and what to avoid (steep land,
  built-up land, water, forest, protected areas, flood zone).
- **Result**: the route with its length, compared with the straight line; steepest section and profile; land
  crossed; river and road crossings; buildings and people within a corridor. Map: route and corridor.
- **Method**: each cell gets a cost from its slope and land cover, and the cheapest path is found with SciPy, which
  is already installed. A test on 1.4 million cells took under a second. Long routes use larger cells.
- **Limits**: for comparing options before a survey, not a design. The costs are relative, not money.
- **New data**: the same two as in section 2.

## 5. Data

| Data | Source | Terms | State |
|---|---|---|---|
| Elevation, land cover, population, buildings, OpenStreetMap | Already used | Already used | Ready |
| River flood depth, 90 m, 10 to 500 years | JRC, CEMS-GloFAS flood hazard v2.1 | Open Database License 1.0, by its README | To add. The files can be read in parts, so no full download |
| Protected areas | OpenStreetMap | Open Database License 1.0 | To add as a layer. 685 mapped in Uganda; elsewhere it may be incomplete |
| Protected areas, official (WDPA) | UNEP-WCMC | No commercial use; no redistribution without written permission | Not used unless IsDB gets permission |

The flood map covers rivers only: not flash floods, coastal floods or small streams. The same data would serve the
planned Flood hazard analysis.

## 6. Order

1. **Site check and comparison**: useful for almost every project, and it brings in the flood and protected-area data.
2. **Best places for new facilities**: needs no new data; suits education, health and water projects.
3. **Best route**: suits transport, energy and water projects, and reuses the data of the first.

## 7. Left out

- Solar and wind resource, off-grid candidates: energy projects only. The Global Solar Atlas can be added as a layer
  of Site suitability instead.
- Service gaps: covered by Access to services, and by section 3.
- Candidate sites: Site suitability already lists and maps them.
- Alternatives comparison: covered by section 2.
