# Local development

By the end of this page you will have the API on port 8000, the analysis worker running,
and the web app on port 5173.

```mermaid
flowchart LR
    U[Browser<br/>localhost:5173] --> V[Vite dev server<br/>:5173]
    V -->|/api, /admin| D[Django runserver<br/>:8000]
    D --> S[(PostgreSQL + PostGIS<br/>database geida)]
    D --> R[(Redis :6379)]
    R --> W[run_worker<br/>Celery]
```

## 1. Get the code

```bash
git clone <repository-url> isdb_geida
cd isdb_geida
```

## 2. Create the Python environment

```bash
cd backend
conda env create -f environment.yml     # creates the "geida" environment (5–10 minutes)
conda activate geida
```

The environment contains Python 3.12, GDAL, PROJ, GEOS, rasterio, shapely 2
and the packages in `requirements.txt` (Django, Celery, Gunicorn, …).

After someone changes `environment.yml` or `requirements.txt`, update with:

```bash
conda env update -f environment.yml --prune
```

## 3. Configure

```bash
cp .env.example .env
```

The defaults work for development: PostgreSQL database `geida` on `localhost:5432` as your
own user without a password (as Postgres.app sets it up), emails printed in the console,
Redis on `localhost:6379`. Every setting is explained in [Configuration](configuration.md).

Development uses PostgreSQL + PostGIS, the same database as production. Install PostgreSQL 15+
with PostGIS 3 (on a Mac, [Postgres.app](https://postgresapp.com) includes both), then create the
database once:

```bash
createdb geida
psql -d geida -c "CREATE EXTENSION postgis"
```

## 4. Create the database and load reference data

```bash
python manage.py migrate                 # creates the tables in the geida database
python manage.py seed                    # CRI library, analysis modules, admin boundaries (from REFERENCE_DATA_DIR/catalog.json)
python manage.py createsuperuser         # your admin account
```

Administrative boundaries and the other large datasets come from the reference data folder
`geida_static_data/` (copy it next to the repository, or set `REFERENCE_DATA_DIR`; see
[Reference data](reference-data.md)). Without it, `seed` loads the small seeds and reports the
missing catalogue. To load only a few countries of GADM first:

```bash
python manage.py seed list                               # what is on disk and loaded
python manage.py seed --only gadm --countries UGA,AZE    # a few countries first
```

## 5. Run the backend and the worker

Open two terminals with the `geida` environment active, both in `backend/`:

=== "Terminal 1: API"

    ```bash
    python manage.py runserver           # http://127.0.0.1:8000
    ```

=== "Terminal 2: worker"

    ```bash
    python manage.py run_worker          # restarts itself when code changes; takes both queues
    ```

!!! tip "No Redis?"
    Set `CELERY_TASK_ALWAYS_EAGER=true` in `backend/.env` and skip the worker. Analyses
    then run inside the web request, so the page waits until they finish.

## 6. Run the frontend

In a third terminal:

```bash
cd frontend
npm install                              # first time: about 2 GB, 1–3 minutes
npm run dev                              # http://localhost:5173
```

Open **http://localhost:5173** (not port 8000: Django serves only the API). Sign in with
the superuser you created.

To point the frontend at another backend: `GEIDA_BACKEND=http://host:port npm run dev`.

## 7. Check that everything works

| Check | Expected |
|---|---|
| http://localhost:5173 | Home page with the IsDB and GEIDA logos |
| http://localhost:5173/admin | Django admin sign-in |
| http://localhost:5173/guide | The user guide with its pictures |
| `/projects` → *New project* | The wizard opens; drawing an area shows its size |
| A project → *Analyses* → run *Area profile* | The run moves from queued to done within a minute or two (the first run for a country downloads its OSM extract) |
| `cd backend && python manage.py test` | All tests pass |

## Shortcuts with make

With `make` installed, the root `Makefile` wraps the same steps (activate `geida` first):

| Command | Does |
|---|---|
| `make setup` | Create `.env` if missing, migrate, seed, `npm install` |
| `make backend` / `make worker` / `make frontend` | Start each process |
| `make seed` / `make seed-list` | Load the reference data / show what is on disk and loaded |
| `make test` | Backend tests and GeoLibre unit tests |
| `make check` | Django checks, missing migrations, frontend type-check |
| `make build` | Production frontend build into `frontend/dist` |
| `make help` | List all targets |

## Daily routine

```bash
git pull
conda activate geida
cd backend && conda env update -f environment.yml --prune   # only if environment.yml changed
python manage.py migrate && python manage.py seed
cd ../frontend && npm install                              # only if package.json changed
```
