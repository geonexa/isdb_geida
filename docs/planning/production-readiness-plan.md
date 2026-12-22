# GEIDA: production readiness plan

Status: draft for discussion, 21 Dec 2026. Built from a code audit of security, operations and features.
Replaces the open parts of `next-steps-plan.md` (18 Nov). Not on the docs site (`docs/planning/` is excluded).

Time left: end of Cycle 2 (31 Dec 2026), then January for hand-over. With the holidays, that is about
four working weeks. **Production first, new features second.**

## 1. Where GEIDA stands

**Built and working locally** (192 backend tests pass):

| Area | What exists |
|---|---|
| Projects | Onboarding (wizard, Excel and submission-form import, now with coordinates), CRI library, review workflow, area of influence, Results Framework (baseline, target) |
| Analyses | 26 analyses in 6 categories (Terrain 5, Water 4, Land 6, People 5, Infrastructure 5, Planning 1); 40 more planned, 10 show their data ("Data only") |
| Toolbox | 186 server-side tools, results saved with the project |
| Reports | PDF plus the new interactive dashboard web report, versions, share links |
| Map and Analytics | Project map with time series player and layout editor; GeoLibre Analytics with the project's layers |
| Data | Catalogue layers (WaPOR L1, WorldCover, Copernicus DEM, JRC, WorldCereal, MODIS, Wayback) in each project's Analyses tab, GADM, OSM. The Data Catalog page is hidden (21 Dec) |

**Not yet true:**
- The last commit is 18 Nov. The report dashboard, coordinate import and fixes since are uncommitted, and none
  of it is on the server.
- No CI runs tests, no browser smoke test, no automated backups, no error alerts.
- Hazards and Monitoring have no analyses; results tracking (progress on indicators) is not built.

## 2. Loopholes found (fix before IsDB users sign in)

### Security, high

| # | Loophole | Where | Fix |
|---|---|---|---|
| S1 | If `DJANGO_ENV` is missing on the server, Django loads **development settings** (DEBUG on, dev secret key). The systemd units don't set it; it relies on `.env` | `config/settings/__init__.py`, `deploy/systemd/*.service` | Default to production; require an explicit `DJANGO_ENV=development` locally; set it in both units |
| S2 | Toolbox accepts **`.vrt` uploads**. A VRT can make GDAL read any file on the server (other projects, `.env`) or fetch URLs (SSRF) | `toolbox/views.py:38`, `toolbox/inputs.py` | Drop `.vrt`; open uploads with an allowed-driver list; block `/vsicurl/` for uploaded files |
| S3 | **No sign-in throttling**: unlimited password guessing on `/api/auth/sign-in/` and `/admin/` | `accounts/views.py` | **Done 22 Dec** (limits on sign-in and `/admin/`; restricting `/admin/` by IP is still open). Per-IP and per-account limit (django-axes or cache-based); restrict `/admin/` by IP in Apache |

### Security, medium

| # | Loophole | Fix |
|---|---|---|
| S4 | Open sign-up, verification and password-reset emails unthrottled (email flooding); resend cooldown is per session | **Limits done 22 Dec**; who may register is still to be decided. Rate limit per IP and email; decide invite-only or IsDB domain allow-list |
| S5 | `layer_clip`, tile proxy, place search, unit union work **without sign-in**: anyone can trigger heavy raster clips and Nominatim searches (IP ban risk) | Require sign-in and throttle |
| S6 | Project owner can **accept evidence from their own runs** (self-approval) | Accept/reject for reviewers only |
| S7 | Import Excel and boundaries zip have **no size or unzip limits** (zip bomb) | Cap upload size, uncompressed size and file count |
| S8 | Share links can be **without an end date**; a link keeps working after the project goes back to draft | Require 7–90 days; stop links when a project returns to draft |
| S10 | No Content Security Policy; report pages run inline scripts | Add CSP; serve report HTML sandboxed |
| S11 | Python dependencies unpinned; the Toolbox WASM engine is downloaded from a CDN without a hash check | Lock file with hashes, `pip-audit`/`npm audit` in CI; pin or ship the engine |
| S12 | Sessions last 2 weeks | 12–24 hours |

Decided 21 Dec: **no limits on runs** per project or per user (the per-project caps on analysis and Toolbox
runs were removed; runs wait in the queue). Fine already: no path traversal, file endpoints check project access, OTP hashed and limited, secure cookies,
HTTPS redirect, no secrets in git, no raw SQL or shell calls.

### Operations

| # | Gap | Fix |
|---|---|---|
| O1 | **No automated backups** (only commands in the docs) | `deploy/scripts/backup.sh`: nightly `pg_dump` + media, 14-day rotation, off-server copy, one restore drill |
| O2 | **Disk grows without limit**: cache 14 GB locally (`cache.trim()` exists but is never called), runs 0.8 GB, every report version ~10–15 MB, abandoned imports | Nightly cleanup command (cache trim, abandoned imports, old tool uploads); disk alert at 80 % |
| O3 | **Errors go unnoticed**: no `django.request` logger, no ADMINS, no Sentry | Error logging to journald and email (or Sentry if IsDB allows) |
| O4 | **Stuck jobs**: after a worker crash runs stay "running", tool runs and report versions stay "building"; `requeue_runs` is manual and covers analyses only | Periodic reaper for all three |
| O5 | Worker stops after 300 s on restart while runs may take 3600 s: a deploy kills long runs | Raise `TimeoutStopSec`; requeue after restart |
| O6 | No health endpoint | `/api/health/`: database, Redis, worker, disk |
| O7 | Deploy builds on the server, `git pull` in place, no backup before `migrate`, no rollback | Backup before migrate; tagged releases; keep the previous build to roll back |
| O8 | No shared cache (each Gunicorn worker has its own) | Redis cache (also needed for S3–S5 limits) |
| O9 | No memory limit on the worker (GDAL, WhiteboxTools can take all RAM) | `MemoryMax` in the unit |
| O10 | Public Nominatim and Overpass have usage limits | Throttle (S5); later self-host or a paid key |
| O11 | Units hard-coded to the terrawatch server (`ecduser`, paths, domain); no IsDB hosting notes | Template the units; IsDB hosting page (proxy, offline, SSO) |

### Quality

| # | Gap | Fix |
|---|---|---|
| Q1 | **No CI**: only the docs workflow | GitHub Actions: backend tests, `makemigrations --check`, frontend typecheck and build |
| Q2 | **No browser smoke test** | Playwright: sign in, project, workspace tabs, a run, a report, Analytics |
| Q3 | **No error boundary** in the frontend: one crash gives a blank page; lazy pages show nothing while loading | Error boundary per route with "Something went wrong, reload"; loading fallback |
| Q4 | All 26 analyses are marked experimental | Mark the checked ones stable after the Moroto acceptance |
| Q5 | `docs/plan.md` (4 Nov) and `docs/updates/` (16 Nov) are out of date | Rewrite from this plan; release note per deploy |
| Q6 | Local backend port: Makefile and Vite still default to 8000 | Leave as is or set `GEIDA_BACKEND` (local only) |

## 3. Features still open (from the 18 Nov plan)

| Area | Status | Keep for hand-over? |
|---|---|---|
| Water wave 1 on WaPOR L1: precipitation, ET, water balance, ET deficit, water productivity, surface water | Time series built; the six analyses not started | **Yes, 2–3 of them** (precipitation, water balance, ET deficit) |
| Indicator tracker (progress over time per CRI) | Not started | **Yes** (supervision needs it) |
| Review emails (submitted, returned, published) | Not started (SMTP is set up) | **Yes**, small |
| Logframe export (PPRR / PIASR / PCR) | Not started; needs a real template from IsDB | If IsDB sends the template |
| Report presets per phase | Not started | After hand-over |
| Hazards and Monitoring analyses (change since baseline, before/after imagery, climate profile, flood-prone land, heat) | Not started | **Change since baseline + before/after imagery**; rest after hand-over |
| Roles: task manager vs analyst (Toolbox and Analytics for analysts) | Partly (roles exist, Toolbox not gated) | **Yes**, small |
| Arabic and French | Not started | After hand-over (large) |
| Country data upload, SSO / ePIASR | Not started | After hand-over; SSO only when IMDT gives a tenant |
| User guide (task manager), admin guide, case study | Partly | **Yes** |

## 4. Where to improve (beyond fixing)

- **Speed of first results**: raster clips and OSM fetches block web workers; move long fetches to the worker
  and show progress.
- **Reports**: the dashboard is ~9 MB per version; store rasters once per version as files instead of inline
  if share links get slow.
- **Lists**: runs and evidence are capped (200/500) rather than paged; page them once projects grow.
- **Analysis trust**: add a "checked against" note per analysis (Moroto acceptance) and mark stable.
- **Onboarding**: the import guide and coordinates help; a sample project in every new account would help more.

## 5. Plan

### Week 1 (22–24 Dec): secure and ship

| # | Task | Done when |
|---|---|---|
| 1.1 | Commit the current work | Clean `git status` |
| 1.2 | S1, S2, S3, S5, S6, S7, S8, S12 | Tests cover each; the production check refuses a missing `DJANGO_ENV` |
| 1.3 | O3 error logging, O6 health endpoint, O8 Redis cache | `/api/health/` green |
| 1.4 | Q1 CI | Green on GitHub |
| 1.5 | Deploy to the server (**only when you say**) | A run and a report version complete on geida.terrawatch.net |

### Week 2 (29–31 Dec): operate

| # | Task | Done when |
|---|---|---|
| 2.1 | O1 backups + restore drill | Restored copy opens a project |
| 2.2 | O2 cleanup and disk alert, O4 reaper, O5, O9 | Killed worker: runs recover; cache stays under its limit |
| 2.3 | O7 safer deploy script | Backup before migrate, rollback documented |
| 2.4 | Q3 error boundary, Q2 smoke test | Smoke test passes locally and on the server |
| 2.5 | S4, S10, S11 | Limits in place; lock file in CI |

### Weeks 3–4 (4–15 Jan): features for hand-over

| # | Task |
|---|---|
| 3.1 | Indicator tracker in the Results tab (progress points, chart baseline → progress → target) |
| 3.2 | Review emails |
| 3.3 | Water: precipitation, water balance, ET deficit (WaPOR L1) |
| 3.4 | Monitoring: change since baseline, before/after imagery |
| 3.5 | Roles: Toolbox and Analytics for analysts only |

### Weeks 5–6 (18–31 Jan): hand-over

| # | Task |
|---|---|
| 4.1 | Load the anchor projects (Uganda, Azerbaijan, Mali first) with runs and a report each |
| 4.2 | Moroto acceptance; mark checked analyses stable (Q4) |
| 4.3 | Task manager guide, admin guide, Moroto case study; rewrite `docs/plan.md` (Q5) |
| 4.4 | IsDB hosting page and templated deploy units (O11); hand-over session |

## 6. Decisions needed

| # | Question | Recommendation | Who |
|---|---|---|---|
| 1 | Sign-up: open, invite-only, or IsDB email domains only | Invite-only plus IsDB domains | IsDB |
| 2 | Error tracking: Sentry (external) or email/log only | Email and logs now; Sentry if IsDB allows | IsDB IT |
| 3 | Where production runs at hand-over: terrawatch or IsDB servers | Decide by early January; affects O11 | IsDB / Sajid |
| 4 | Logframe template (PPRR / PIASR / PCR) | Ask for one real example of each | IsDB |
| 5 | Which features move after hand-over (Arabic/French, SSO, country data, presets) | As in section 3 | Sajid |

## 7. Risks

- **Holiday period**: week 2 may be short; weeks 1 and the backup task are the ones to protect.
- **Undeployed work**: five weeks of changes are only on this machine; deploy in week 1.
- **Server disk and memory**: check before loading the anchor projects (cache alone reached 14 GB locally).
- **External services** (WaPOR, Earth Search, TiTiler, Nominatim, Overpass): failures show as run errors;
  no alerting yet beyond O3.
