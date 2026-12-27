# Backend

The backend (`backend/`) is a Django project that serves only JSON under `/api/` and the
Django admin under `/admin/`. It never renders the web app's pages.

## Django apps

| App | URL prefix | Responsibility |
|---|---|---|
| `accounts` | `/api/auth/` | Session sign-in (email or username), registration with emailed code, password reset, limits on repeated attempts (`limits.py`) |
| `core` | `/api/site/` | Site content (navigation, sections), JSON error helpers, startup checks, the admin's look |
| `reference` | none | Reference data: `REFERENCE_DATA_DIR/catalog.json`, the `seed` command, a record of each load |
| `geoportal` | `/api/geoportal/` | Basemaps and place search for every map; layer catalogue, raster tiles and GeoTIFF clips through TiTiler, saved areas (used by the Data Catalog page, hidden for now) |
| `boundaries` | `/api/boundaries/` | GADM administrative units (levels 0–3): search, GeoJSON, point lookup, union |
| `projects` | `/api/projects/` | Projects, areas, indicators, CRIs, documents, import, review workflow, project data-catalog layers |
| `analysis` | `/api/analysis/` | Module registry, runs (start, cancel, delete), datasets, evidence; OSM and vector helpers |
| `toolbox` | `/api/toolbox/` | Processing Toolbox: curated GeoLibre tools run on the server with wasmtime, GEIDA's own buffer, dissolve and zonal statistics, saved tool runs, uploads |
| `reports` | `/api/reports/` | Project reports: reports and frozen versions (web page + PDF with WeasyPrint), SVG maps and charts, share links |

Each app has the same shape: `models.py`, `views.py` (plain JSON views), `urls.py`,
`admin.py`, `tests*.py`, and `management/commands/` for data loaders.

The admin is Django's own with GEIDA's look: `apps/core/admin_site.py` (menu and overview),
`apps/core/admin_ui.py` (status labels, read-only tables), `templates/admin/` and
`apps/core/static/admin/geida/`. A new table goes in its app's `admin.py` and in `MENU`.

## Settings

```
backend/config/
├── settings/
│   ├── __init__.py      imports development or production, chosen by DJANGO_ENV
│   ├── base.py          shared settings: apps, paths, Celery queues, email, data services
│   ├── development.py   PostgreSQL + PostGIS (local), DEBUG on
│   └── production.py    PostgreSQL + PostGIS, secure cookies, secret key required
├── urls.py              /admin and /api/* routing
├── celery.py            Celery application
└── wsgi.py, asgi.py
```

`DJANGO_SETTINGS_MODULE` is always `config.settings`, for Gunicorn, Celery and
`manage.py` alike. Every value read from the environment is listed in
[Configuration](../setup/configuration.md).

## API reference

All responses are JSON. Writes need the `X-CSRFToken` header; `GET /api/auth/csrf/`
sets the cookie. Unknown `/api/` paths return a JSON 404.

| Area | Endpoints (relative to the prefix) |
|---|---|
| Auth `/api/auth/` | `GET csrf/` · `GET me/` · `POST sign-in/` · `POST sign-out/` · `POST register/` · `GET,POST verify/` · `POST verify/resend/` · `POST password-reset/` · `GET,POST password-reset/<uid>/<token>/` |
| Site `/api/site/` | `GET /` |
| Data Catalog `/api/geoportal/` | `GET config/` · `GET basemaps/` · `GET layers/<id>/tiles/?year=` · `GET layers/<id>/xyz/<z>/<x>/<y>.png` · `POST layers/<id>/clip/` · `GET search/?q=` (place search) · `GET,POST areas/` · `PATCH,DELETE areas/<id>/` |
| Boundaries `/api/boundaries/` | `GET units/?iso3=&level=&parent=&q=` · `GET units/geojson/` · `GET units/<gid>/` · `GET at/?lon=&lat=` · `GET world/` · `POST union/` |
| Projects `/api/projects/` (a project comes with the user's `permissions`: `can_edit`, `can_run`, `can_submit`, …) | `GET,POST /` · `GET meta/` · `GET cri/?q=` · `POST area/preview/` · `GET import/template/` · `POST import/preview/` · `POST import/commit/` · `GET,PATCH,DELETE <code>/` · `PUT <code>/area/` · `PUT <code>/indicators/` · `PUT <code>/documents/` · `POST <code>/submit/`, `return/`, `publish/`, `visibility/` |
| Project data layers (catalogue layers cut to the project's area; the list holds only those offered on their own, today the satellite image animation: `ANIMATIONS` in `apps/geoportal/project_rs.py`) | `GET <code>/satellite/` · `GET <code>/satellite/<id>/tiles/?year=&cmap=&range=` · `GET <code>/satellite/<id>/xyz/<z>/<x>/<y>.png` · `GET <code>/satellite/<id>/download/` |
| Analysis `/api/analysis/` | `GET datasets/` · `GET modules/?project=` · `GET,POST runs/` · `GET,DELETE runs/<id>/` · `POST runs/delete/` · `POST runs/<id>/cancel/` · `GET runs/<id>/files/<name>` · `GET evidence/` · `POST evidence/<id>/accept/`, `reject/`, `undo/` |
| Toolbox `/api/toolbox/` | `GET tools/` · `GET <code>/inputs/` · `GET,POST <code>/runs/` · `GET,PATCH,DELETE runs/<id>/` · `POST runs/<id>/cancel/` · `POST runs/delete/` · `GET runs/<id>/files/<name>` · `GET,POST <code>/uploads/` · `DELETE uploads/<id>/` |
| Map layouts | `GET,PUT /api/projects/<code>/map-layout/` · `GET,POST,DELETE /api/projects/map-templates/` |
| Reports `/api/reports/` | `GET,POST <code>/` · `GET <code>/runs/` · `GET,PATCH,DELETE <id>/` · `GET <id>/preview/` · `POST <id>/generate/` · `POST,DELETE <id>/share/` · `GET versions/<id>/` · `GET versions/<id>/pdf` · `GET shared/<token>/` (no sign-in) · `GET shared/<token>/pdf` |
| Project layers (Analytics) | `GET /api/projects/<code>/layers/` (area, analysis and Toolbox outputs with file URLs) · `GET /api/projects/<code>/layers/area/` (area as GeoJSON) · `GET /api/projects/<code>/layers/location/` · `GET /api/projects/<code>/layers/<id>/raster/` (raster for display; colours in `X-GEIDA-Style`) |

## Background work

```mermaid
sequenceDiagram
    participant UI as Web app
    participant API as Django API
    participant Q as Redis
    participant W as Celery worker
    UI->>API: POST /api/analysis/runs/
    API->>API: create ModuleRun (queued)
    API->>Q: enqueue run id (after commit)
    API-->>UI: 201 run
    W->>Q: take run id
    W->>W: load analyses/<category>/<id>/run.py, fetch inputs
    W->>W: write outputs to media/runs/<id>/
    W->>API: (database) status done, Evidence rows
    loop every 2.5 s
        UI->>API: GET /api/analysis/runs/<id>/
    end
```

- Two queues: `celery` (analyses, Toolbox tools, reports) and `heavy` (tools in `HEAVY_TOOLS`, today zonal statistics), so a
  very large raster doesn't hold up other runs. The server has one service for each; `manage.py run_worker` takes both.
- A run has a hard time limit (`ANALYSIS_TIME_LIMIT`, default one hour).
- If Redis restarts, runs left in *queued* can be re-queued with
  `python manage.py requeue_runs` (add `--stale N` to include runs *running* for more
  than N minutes).
- With `CELERY_TASK_ALWAYS_EAGER=true`, runs execute inside the request, with no Redis
  or worker. Use this only on a development machine.

## Management commands

| Command | What it does |
|---|---|
| `seed [--only ID] [--countries UGA,AZE] [--path DIR] [--force] [--dry-run]` | Load the required reference data and register the analyses; idempotent, run on every deploy |
| `seed list` | Every dataset: files on disk, rows, last load |
| `load_cri [csv]` | CRI library only |
| `sync_modules` | Register the analyses found in `backend/analyses/` |
| `load_admin_units [--countries] [--levels] [--replace]` | GADM administrative units only |
| `new_analysis <category> <id>` | Create an analysis folder from the template |
| `check_analyses [--env]` | Check every manifest, run function, dataset, legend and document |
| `run_analysis <id> --project CODE [--param NAME=VALUE]` | Run one analysis now, without the queue |
| `document_analyses [--check]` | Write `docs/analyses/` (or check it is up to date) |
| `run_worker [-c N] [--noreload]` | Celery worker; reloads on code change when `DEBUG` is on |
| `requeue_runs [--stale N]` | Re-queue runs stuck in *queued* (or *running* for over N minutes) |

## Conventions

- Views return `JsonResponse`; raise `apps.core.api.BadRequest` for a 400 and parse input
  with `json_body(request)`.
- Every schema change has a migration. Changes to reference tables go through `seed`,
  not data migrations.
- Python follows PEP 8 with 120-character lines; modules and public functions have
  docstrings.
