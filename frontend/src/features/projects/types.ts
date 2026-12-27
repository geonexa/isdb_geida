// Types for the project onboarding API (/api/projects/).
import type { LngLat } from "@/shared/map/draw/geometry";
import type { DrawTask } from "@/shared/map/draw/useDraw";
import type { Geometry } from "geojson";

export type Option = { value: string; label: string };
export type Country = { iso3: string; iso2: string; name: string; bbox: [number, number, number, number] };
export type BBox = [number, number, number, number];

export type Meta = {
  countries: Country[];
  sectors: Option[];
  themes: Option[];
  stages: Option[];
  hubs: Option[];
  statuses: Option[];
  levels: Option[];
  tiers: Option[];
  geo_roles: Option[];
  doc_types: Option[];
  area_methods: Option[];
  user: { signed_in: boolean; is_reviewer: boolean };
};

export type CRI = {
  code: string;
  name: string;
  unit: string;
  group_no: number;
  group_name: string;
  per_annum: boolean;
  sex_disaggregated: "yes" | "no" | "to_confirm";
  geida_role: string;
  candidate_module: string;
  notes: string;
};

export type Visibility = "shared" | "private";

export type AreaBrief = { method: string; area_km2: number; centroid: [number, number]; bbox: BBox };

export type ProjectItem = {
  code: string;
  title: string;
  country_iso3: string;
  country_name: string;
  location: string;            // as described by the project team, may be empty
  sector: string;
  sector_label: string;
  stage: string;
  status: "draft" | "review" | "published";
  status_label: string;
  visibility: Visibility;       // who sees it once published
  source: "manual" | "import" | "form";
  hub: string;
  owner: string;
  created: string;
  updated: string;
  area: AreaBrief | null;
  indicator_count: number | null;
  can_edit: boolean;
};

export type Indicator = {
  id?: number;
  level: string;
  statement: string;
  unit: string;
  cri: CRI | null;
  tier: string;
  baseline_value: number | null;
  baseline_year: number | null;
  target_value: number | null;
  target_year: number | null;
  means_of_verification: string;
  sex_disaggregated: boolean;
  geo_role: string;
  warnings?: string[];
  evidence?: { value: number | null; unit: string; instrument: string; role: string; reference_date: string; run: number } | null;
};

export type Doc = { id?: number; doc_type: string; title: string; url: string };
export type Component = { name: string; description: string };

export type Project = ProjectItem & {
  start_date: string | null;
  end_date: string | null;
  otl: string;
  themes: string[];
  components: Component[];
  source_info: Record<string, string>;
  review_comment: string;
  submitted_at: string | null;
  published_at: string | null;
  area: (AreaBrief & {
    notes: string[];
    source_name: string;
    admin_gids: string[];
    buffer: { lon?: number; lat?: number; km?: number };
    geometry: Geometry;
    updated: string;
  }) | null;
  indicators: Indicator[];
  documents: Doc[];
  geida_support: { cri: string; name: string; role: string; module: string; status: string }[];
  log: { action: string; user: string; detail: Record<string, unknown>; created: string }[];
  missing_to_submit: string[];
  permissions: {
    can_edit: boolean;
    can_review: boolean;
    can_run: boolean;
    can_submit: boolean;
    can_return: boolean;
    can_publish: boolean;
    can_set_visibility: boolean;
    can_delete: boolean;
  };
};

export type AreaPreview = {
  geometry: Geometry;
  area_km2: number;
  parts: number;
  bbox: BBox;
  inside_country: number | null;
  notes: string[];
  method: string;
  source_name?: string;
  features?: { index: number; name: string; geom_type: string; whole_world: boolean; selected: boolean }[];
};

export type ImportRow = {
  row: number;
  code: string;
  title: string;
  country: string;
  sector: string;
  stage: string;
  action: "new" | "update" | "error";
  errors: string[];
  warnings: string[];
  suggestion: { type: "country" | "point"; label: string } | null;
  boundary: "file" | "link" | "none";
  boundary_file?: string;
  documents: Doc[];
  source_info?: Record<string, string>;
};

// Analysis modules (/api/analysis/)
export type DatasetInfo = { id: string; title: string; kind: string; resolution: string; version: string; reference_date: string; citation: string; licence: string };
/** point: [lon, lat], picked on the project map in the run form (default null = the user must pick). */
/** Shown (or offered) only while other parameters have one of these values. */
export type ParamWhen = Record<string, (number | string)[]>;
export type YearOption = { value: string; label: string };
export type ModuleParam = {
  name: string; type: "number" | "choice" | "point" | "line" | "polygon" | "criteria" | "layer" | "text" | "boolean" | "period";
  default: number | string | [number, number] | Criterion[] | null; label: string;
  min?: number; max?: number; choices?: { value: number | string; label: string; when?: ParamWhen | null }[];
  when?: ParamWhen | null;
  /** layer: the geometry the project layer must have. */
  geometry?: "polygon" | "line" | "point" | null;
  /** period: months ("YYYY-MM") from `first` to `last`, or years, always (`yearly`) or while `yearly_when` holds. */
  first?: string; last?: string; first_year?: string; last_year?: string; yearly?: boolean; running_year?: string; yearly_when?: ParamWhen | null; running_when?: ParamWhen | null;
  /** period: the years the data has (newest first), others while `when` holds, and whether it may be left out ("none"). */
  years?: YearOption[]; other_years?: { when: ParamWhen; years: YearOption[] }[]; optional?: boolean;
  /** criteria: the layers conditions can use. */
  layers?: CriteriaLayer[];
};
/** A layer a site-suitability condition can test: a range of values or classes. */
export type CriteriaLayer = { id: string; label: string; kind: "range" | "classes"; unit?: string; group?: string; classes?: { value: number | string; label: string }[] };
/** One condition: limits (range) or classes, a weight, and whether failing it excludes the land. */
export type Criterion = { layer: string; min?: number | null; max?: number | null; classes?: (number | string)[]; weight: number; must: boolean };
/** How a run's vector output is drawn (see backend/modules/README.md, "Vector styles"). */
export type VectorStyle = {
  color?: string; radius?: number; width?: number; opacity?: number;
  /** Swatch shape in the layer panel and legends (default: point). */
  shape?: "point" | "line" | "polygon";
  property?: string;
  classes?: { value: string | number; color: string; label: string; radius?: number; width?: number }[];
  steps?: { from: number; color: string; label: string }[];
};
export type ModuleCategory = { id: string; title: string; description: string; icon: string; order: number; modules: number; planned?: number };
/** An analysis in the catalogue plan, not built yet (backend/modules/planned.yaml). */
export type PlannedAnalysis = { id: string; title: string; question: string; category: string; phases: string[] };
export type ModuleInfo = {
  id: string; version: string; title: string; question: string; description: string; status: string; category: string;
  themes: string[]; phases: string[]; cri: { code: string; role: string; name?: string; unit?: string }[];
  inputs: { name: string; required: boolean; label: string; type: string; dataset: DatasetInfo | null }[];
  data: { title: string; citation: string }[];
  parameters: ModuleParam[]; citations: string[];
  availability?: { status: "ready" | "needs_data" | "not_available"; reasons: string[] };
  cri_in_project?: string[];
  /** Position in its category, simple analyses first. */
  order: number;
};
export type RunOutput =
  | { type: "metric"; name: string; title: string; value: number | string; unit: string; note?: string }
  | { type: "table"; name: string; title: string; columns: { key: string; label: string; unit?: string }[]; rows: Record<string, string | number>[]; note?: string }
  | { type: "image"; name: string; title: string; file: string; bounds: [number, number, number, number]; legend: { label: string; color: string }[] }
  /** Raster result: map preview (file, PNG), values as a cloud-optimised GeoTIFF (data_file), legend and statistics. */
  | { type: "raster"; name: string; title: string; file: string; data_file: string; bounds: [number, number, number, number];
      legend: { label: string; color: string }[]; unit?: string; resolution_m?: number;
      stats?: { count: number; min: number | null; max: number | null; mean: number | null };
      /** Reaches beyond the area of influence: the map zooms out to this box. */
      fit?: [number, number, number, number] }
  | { type: "vector"; name: string; title: string; file: string; style: VectorStyle; fit?: [number, number, number, number] }
  | { type: "file"; name: string; title: string; file: string }
  /** A chart: one series per line (or bars), x as text (a period), y a number or null (a gap). */
  | { type: "chart"; name: string; title: string; kind: "line" | "bar"; x_label?: string; y_label?: string; unit?: string;
      note?: string; series: { name: string; points: [string, number | null][] }[];
      /** false: the y axis fits the values instead of starting at 0 (heights). */
      zero?: boolean;
      /** Label every n-th x value (default: about five labels). */
      x_every?: number;
      /** [lon, lat] of every x value (a chart along a line): hovering marks the place on the map. */
      places?: LngLat[] };
export type Evidence = {
  /** analysis: the name of the analysis the value came from. */
  id: number; run: number; analysis: string; cri: string; indicator: number | null; indicator_statement: string; phase: string; instrument: string;
  label: string; value: number | null; unit: string; reference_date: string; role: string; caveats: string;
  method: { module: string; version: string; params: Record<string, unknown> }; data: DatasetInfo[];
  status: "proposed" | "accepted" | "rejected"; reviewed_by: string; reviewed_at: string | null; created: string;
};
export type Run = {
  id: number; project: string; module: string; module_title: string; module_version: string; phase: string; instrument: string;
  params: Record<string, unknown>;
  /** The settings as the form names them (run detail only). */
  settings?: { label: string; value: unknown }[];
  status: "queued" | "running" | "done" | "failed" | "cancelled"; progress: number; error: string;
  created: string; started: string | null; finished: string | null; created_by: string; summary: string;
  outputs?: RunOutput[]; datasets?: DatasetInfo[]; log?: string; evidence?: Evidence[];
  /** The current user may delete it (their run, or a reviewer; finished; no accepted evidence). */
  can_delete?: boolean; size_bytes?: number;
};

/** Asks for something to be drawn on the project map, with the drawing toolbox (shared/map/draw). */
export type SetDrawTask = (task: DrawTask | null) => void;
