# Testing

## Backend

```bash
cd backend
conda activate geida
python manage.py test --parallel 3          # every app
python manage.py test apps.analysis         # one app
python manage.py test apps.analysis.tests_osm.RegionTests   # one test class
python manage.py test analyses.infrastructure.buildings      # one analysis' own tests
python manage.py check_analyses             # every analysis manifest, run(), datasets, docs
python manage.py makemigrations --check --dry-run            # schema changes have migrations
python manage.py check                      # Django system checks
```

| Test module | Covers |
|---|---|
| `apps/accounts/tests.py` | Registration, sign-in, emails, limits on repeated attempts |
| `apps/core/tests.py` | Admin pages, users and roles |
| `apps/projects/tests.py` | Project onboarding: projects, areas, indicators, review workflow, who can edit and run |
| `apps/reference/tests.py` | The `seed` command and the reference data catalogue |
| `apps/toolbox/tests.py` | Toolbox catalogue, inputs, runs, GEIDA's own buffer, dissolve and zonal statistics |
| `apps/reports/tests.py` | Reports, versions, share links, charts |
| `apps/boundaries/tests.py` | World outlines for small-scale maps |
| `apps/geoportal/tests.py` | Catalogue, basemaps, raster tiles and clips, project data-catalog endpoints, view-only layers |
| `apps/analysis/tests.py` | Every catalogue module on an offline fixture; per-unit totals add up |
| `apps/analysis/tests_osm.py` | OSM taxonomy, Geofabrik region choice, extracts, Overpass fallback |
| `apps/analysis/tests_vector.py` | shapely helpers: zones, distances, lengths, equal-area projection |
| `apps/analysis/tests_zonal.py`, `tests_whitebox.py` | Zonal statistics; WhiteboxTools runs at the same time |
| `apps/analysis/data/test_*.py` | Elevation, MODIS, periods and site lists |
| `apps/analysis/tests_parked.py` | Parked raster modules (skipped without rasterio data) |
| `apps/analysis/tests_framework.py` | Manifest schema, output check, area limits, `new_analysis`, `check_analyses`, `run_analysis` |
| `analyses/<category>/<id>/tests/` | Each analysis' own tests (`AnalysisTestCase`), found by `manage.py test` |

Tests need neither Redis nor network access: analyses run eagerly against small fixture
datasets in a temporary `DATA_DIR`, and external services are mocked.

## Frontend

```bash
cd frontend
npx tsc -p tsconfig.app.json --noEmit       # GEIDA type-check, seconds
npm run typecheck                           # GEIDA + GeoLibre
npm run test:map                            # map drawing tools
npm run test:gis                            # GeoLibre unit tests
npm run build                               # full production build
```

## Before every release

Run `make check && make test` from the repository root (with `geida` active), or the
commands above. The checklist is in [Releasing an update](../deploy/releases.md).

## Manual checks

After a change to the interface, check in a browser:

| Area | Check |
|---|---|
| Home | Loads; navbar has Home, Projects, Analytics and Knowledge Hub and shows the IsDB and GEIDA logos; footer shows "Powered by" Terra · Expo City Dubai |
| Projects | List, wizard (draw an area), a project workspace |
| User guide, case studies | Open without signing in; a topic and a case study load with their pictures; a report downloads |
| Project workspace | Run an analysis as the owner, also on a submitted project; Layers panel: a layer on and off, restyle a run output; map export to PDF with the overview showing the country boundary |
| Toolbox | Buffer a road: the zone has no holes or missing parts; zonal statistics finishes |
| Reports | Generate a version; the PDF and the web report open; a share link opens in a private window |
| Analytics | Workspace opens |
| Accounts | Sign in, sign out |
