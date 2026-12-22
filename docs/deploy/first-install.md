# First-time installation

These steps install GEIDA on a new Ubuntu server. Run them as the application user
(`ecduser` in the provided files) with `sudo` rights. Allow about two hours, most of it
spent loading boundaries and building the frontend.

## 1. System packages

```bash
sudo apt update
sudo apt install -y apache2 postgresql postgis redis-server git certbot python3-certbot-apache
sudo a2enmod ssl proxy proxy_http headers expires deflate rewrite
```

Install Miniconda (or Miniforge) for the application user:

```bash
curl -fsSLO https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p ~/miniconda3
~/miniconda3/bin/conda init bash && exec bash
```

Install Node.js 22 (needed to build the frontend):

```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt install -y nodejs
```

## 2. Database

```bash
sudo -u postgres createuser geida -P            # choose a strong password
sudo -u postgres createdb geida -O geida
sudo -u postgres psql -d geida -c "CREATE EXTENSION postgis;"
```

## 3. Code and Python environment

```bash
cd ~
git clone <repository-url> isdb_geida
cd isdb_geida
conda env create -f backend/environment.yml
conda activate geida
```

## 4. Configuration

```bash
cp backend/.env.example backend/.env
nano backend/.env
```

Set at least: `DJANGO_ENV=production`, `DJANGO_SECRET_KEY`, the `POSTGRES_*` values,
`DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL`, the `EMAIL_*`
values and, if the data folders live elsewhere, `REFERENCE_DATA_DIR` and `DATA_DIR`. See the
[production example](../setup/configuration.md#example-production-env).

```bash
chmod 600 backend/.env
```

## 5. Large datasets

Copy the reference data folder `geida_static_data/` (GADM, HydroATLAS, `catalog.json`) next to
the repository, or set `REFERENCE_DATA_DIR`; see [Reference data](../setup/reference-data.md).
The runtime cache (`DATA_DIR`, default `.cache/` in the repository) fills itself; OSM
extracts download on first use, and on a server without internet are copied into `DATA_DIR/osm/`.

## 6. Schema, reference data, static files

```bash
cd ~/isdb_geida/backend
python manage.py check --deploy
python manage.py migrate
python manage.py shell -c "from apps.toolbox import engine; engine.manifests()"   # Toolbox engine, fetched once (or set GEOLIBRE_WASM)
python manage.py seed                      # required datasets: modules, CRI library, admin units (first run slow)
python manage.py createsuperuser
python manage.py collectstatic --noinput
```

## 7. Frontend build

```bash
cd ~/isdb_geida/frontend
npm ci
npm run build                               # -> frontend/dist (needs ~6 GB RAM)
```

## 8. Services

```bash
cd ~/isdb_geida
# Review User=, WorkingDirectory= and the conda path in the three files first.
sudo cp deploy/systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now redis-server geida-api geida-worker geida-worker-heavy
systemctl status geida-api geida-worker geida-worker-heavy --no-pager
```

## 9. Apache and HTTPS

```bash
# Review ServerName and the /home/ecduser/... paths first.
sudo cp deploy/apache/geida.conf /etc/apache2/sites-available/geida.conf
sudo certbot certonly --apache -d geida.terrawatch.net
sudo a2ensite geida
sudo apache2ctl configtest && sudo systemctl reload apache2
```

Apache must be able to read `frontend/dist` and `backend/staticfiles`. If the home
directory is private: `chmod o+x /home/ecduser`.

## 10. Verify

| Check | Command or action | Expected |
|---|---|---|
| API | `curl -sI https://geida.terrawatch.net/api/site/` | First line `HTTP/2 200` |
| Web app | Open the site | Home page loads over HTTPS |
| Admin | `/admin`, sign in as the superuser | Admin dashboard |
| Worker | Run *Area profile* on a test project | Run finishes; `journalctl -u geida-worker` shows it |
| Heavy worker | Run *Zonal statistics by polygon* in the project's Toolbox | Run finishes; `journalctl -u geida-worker-heavy` shows it |
| Email | Register a test account | Verification code arrives |

Then create the reviewer accounts ([Users and roles](../introduction/roles.md))
and record the installation in the [Changelog](../changelog.md).
