# Frontend

The frontend (`frontend/`) is one React single-page application that contains every GEIDA
screen, including the GeoLibre GIS workspace. It talks only to the Django API under
`/api/`.

## Stack

| Concern | Choice |
|---|---|
| Language | TypeScript (strict) |
| UI | React 19, React Router 7 |
| Build | Vite 8 (one build for GEIDA and GeoLibre) |
| Server state | TanStack React Query |
| Maps | MapLibre GL (project maps, map export), GeoLibre (Analytics), OpenLayers (Data Catalog, hidden for now) |
| Icons | lucide-react |
| Styles | Plain CSS with design tokens (`shared/styles/geida.css`); GeoLibre's Tailwind is scoped to the Analytics page |

## Application structure

```
frontend/src/
├── app/                   application shell
│   ├── main.tsx           entry point: providers and router
│   ├── router.tsx         every route, with lazy-loaded pages
│   └── layout/            Layout, AuthLayout, Navbar, Footer
├── features/              one folder per product area
│   ├── auth/              session user (AuthContext) and account pages
│   ├── site/              home page, content sections, 404
│   ├── guide/             user guide: text (content.ts), picture markers (shots.ts), shared blocks (blocks.tsx)
│   ├── case-studies/      case studies: one text file each (moroto.ts, karabakh-canal.ts), listed in content.ts
│   ├── projects/          list, wizard, import, workspace (analyses, evidence, reports), ProjectMap
│   ├── geoportal/         Data Catalog (OpenLayers engine), hidden for now
│   ├── toolbox/           project Toolbox tab: tools, saved results, files (runs on the server, apps/toolbox)
│   ├── gis/               mounts the GeoLibre workspace at /analytics
│   └── print/             map layout editor and export
└── shared/                code used by two or more features
    ├── api/               client.ts (fetch wrapper), API types
    ├── components/        Field, Toasts, Confirm, BasemapPicker, icons
    ├── lib/               DOM and site-content helpers
    ├── map/               shared basemap list and remembered choice, place search, drawing tools (draw/)
    └── styles/            design system, basemap picker, catalog window
```

Rules: a new product area goes in `features/<name>/`; anything used by two features moves
to `shared/`; imports across features use the `@/` alias (`@/shared/api/client`).

## Routes

| Path | Page | Access |
|---|---|---|
| `/` | Home | Public |
| `/:slug` | Content section from the site menu | Public |
| `/guide`, `/guide/:topic` | User guide | Public |
| `/case-studies`, `/case-studies/:slug` | Case studies | Public |
| `/projects` | Project list | Signed in |
| `/projects/new`, `/projects/:code/edit` | Onboarding wizard | Signed in |
| `/projects/import` | Bulk import | Signed in |
| `/projects/review` | Review queue | Reviewers |
| `/projects/:code` | Project workspace | Signed in, by project status |
| `/analytics` | GIS workspace (GeoLibre) | Signed-in users only |
| `/accounts/sign-in`, `/accounts/register`, `/accounts/verify`, `/accounts/password-reset/…` | Accounts | Public |

`/user-guide` redirects to `/guide`; `/geoportal`, `/geo-portal` and `/geo-portal/classic` redirect to `/projects` while the
Data Catalog is hidden. Signed-in pages are wrapped in `RequireSignIn`, which sends visitors to sign in and back.

## Data flow

1. `AuthProvider` loads `GET /api/auth/me/` once (which also sets the CSRF cookie) and
   exposes the user and roles to every page.
2. Pages read data with React Query hooks that call `api()` from
   `shared/api/client.ts`.
3. Writes use the same client. It sends `X-CSRFToken` and turns Django's error JSON
   into an `ApiError` with field errors.
4. Buttons follow the `permissions` that come with each project (`can_edit`, `can_run`, …), never the role alone; the server
   checks the same rights again.
5. Running analyses are re-fetched every 2.5 seconds until they finish.

## Maps

- **One basemap list.** Every map reads the basemaps from the backend catalogue
  (`GET /api/geoportal/basemaps/`) through `useBasemaps()` and shows the same
  `<BasemapPicker>`. The choice is remembered in the browser (`geida.basemap`). Add a
  basemap in `backend/apps/analysis/data/catalog.py` and every map gets it.
- **Project map** (`features/projects/ProjectMap.tsx`): MapLibre map with the area of
  influence, run outputs (images and vectors), data-catalog tile layers and the map
  export button.
- **Map export** (`features/print/`): a layout editor that renders the page as SVG and
  exports SVG, PNG or PDF. The map items are captured from an off-screen MapLibre map at
  the page size and resolution, so prints are sharp at any paper size.

## GIS workspace (GeoLibre)

`/analytics` renders the GeoLibre workspace (MIT licence) below the GEIDA navbar. Its
source is vendored in `frontend/gis/` and built together with GEIDA:

- npm workspaces link `gis/packages/*`; `vite.config.ts` reuses GeoLibre's Vite plugins.
- `features/gis` mounts it through the `virtual:gis-mount` module, loaded on first visit.
- A PostCSS step scopes GeoLibre's styles to the Analytics page and GEIDA's styles to
  everything else.
- GeoLibre's static files are served at `/gis-assets/`.
- The Analytics workspace bundles its own copy of the GeoLibre processing engine (`geolibre-wasm`). The
  project Toolbox doesn't run in the browser: it calls the server (`/api/toolbox/`), which runs the same engine.
- **Project layers** (`gis/apps/web/src/components/panels/GeidaProjectLayers.tsx`, shown in GeoLibre's Layers
  panel): a project picker and the project's layers from `GET /api/projects/<code>/layers/`. Vectors are added
  with the store's `addGeoJsonLayer` (styled from the run's style), rasters with `addRasterToMap` from the
  downloaded GeoTIFF (Django's file responses don't serve byte ranges, so the file is fetched whole). Classified rasters use the GeoTIFF's colour table (`colormap: palette`); continuous ones the named colour map nearest to the legend palette, sampled from the renderer's colour-map sprite.

Keep changes inside `frontend/gis/` small and limited to what a GEIDA feature needs.

## Scripts

| Command | What it does |
|---|---|
| `npm run dev` | Development server on :5173 with the API proxy |
| `npm run build` | Copy the processing engine, type-check everything, build into `dist/` |
| `npm run typecheck` | Type-check GEIDA and GeoLibre |
| `npx tsc -p tsconfig.app.json --noEmit` | Type-check GEIDA sources only (seconds) |
| `npm run test:map` | Tests of the map drawing tools |
| `npm run test:gis` | GeoLibre unit tests |
| `npm run preview` | Serve the built `dist/` locally |
