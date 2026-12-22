import { useAppStore, useLayersWhen, type GeoLibreLayer } from "@geolibre/core";
import type { MapEngine } from "@geolibre/map";
import {
  Button,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  Input,
  Label,
  Select,
} from "@geolibre/ui";
import { AlertCircle, CheckCircle2, Download, Loader2, Play, Square } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactElement, type RefObject } from "react";

import {
  addVectorToMap,
  getJson,
  postJson,
  PROJECT_LAYERS_CHANGED,
  rememberedProject,
  rememberProject,
  type GeidaVectorStyle,
  type ProjectItem,
} from "../../lib/geida-projects";
import { fetchableUrl } from "../../lib/url-utils";

/**
 * GEIDA: zonal statistics on GEIDA's server (the Toolbox tool `geida_zonal_statistics`), in place of GeoLibre's own,
 * which needs a local Python service. The rasters and polygons are the project's (Data Catalog, results, files) or
 * layers of this map, which are first saved with the project's files. The result is added to the map.
 */
const TOOL = "geida_zonal_statistics";
const MAP = "On this map";

type Ref = Record<string, string | number>;
interface Option {
  key: string;
  label: string;
  kind: string;
  group: string;
  years?: number[];
  ref?: Ref;
  layer?: GeoLibreLayer;
}
interface Param {
  name: string;
  label: string;
  description: string;
  kind: string;
  layer_kind?: string;
  choices?: string[];
  choice_labels?: string[];
  shown?: boolean;
  default?: unknown;
}
interface Output {
  name: string;
  kind: string;
  file: string;
  geojson?: string;
  style?: GeidaVectorStyle;
  columns?: string[];
  rows?: string[][];
  row_count?: number;
}
interface Run {
  id: number;
  name: string;
  status: "queued" | "running" | "done" | "failed";
  error: string;
  progress: number;
  stopping: boolean;
  outputs: Output[];
  report?: Record<string, string | number> | null;
}

/** Order of the report's lines (the database keeps none). */
const REPORT = ["Raster", "Grid", "Polygons", "Polygons outside the raster", "Polygons partly outside the raster", "Polygons without data", "Method", "Note"];

const active = (r: Run | null) => r?.status === "queued" || r?.status === "running";
const fileUrl = (run: number, name: string) => `/api/toolbox/runs/${run}/files/${encodeURIComponent(name)}`;
const message = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong. Try again.");

function hasPolygons(l: GeoLibreLayer) {
  return !!l.geojson?.features.some((f) => f.geometry?.type === "Polygon" || f.geometry?.type === "MultiPolygon");
}

/** Layers of this map that can be sent: polygons drawn or loaded here, and rasters opened from a file. */
function mapOptions(layers: GeoLibreLayer[], known: Set<string>): Option[] {
  const out: Option[] = [];
  for (const layer of layers) {
    if (layer.sourcePath?.startsWith("geida:") || known.has(layer.name)) continue; // listed under the project already
    if (layer.type === "geojson" && hasPolygons(layer)) {
      out.push({ key: `map:${layer.id}`, label: layer.name, kind: "vector", group: MAP, layer });
    } else if (fetchableUrl(layer.metadata.localBytesUrl)) {
      out.push({ key: `map:${layer.id}`, label: layer.name, kind: "raster", group: MAP, layer });
    }
  }
  return out;
}

async function layerFile(layer: GeoLibreLayer): Promise<File> {
  const safe = layer.name.replace(/[^\w.-]+/g, "_").slice(0, 80) || "layer";
  if (layer.geojson) {
    const features = layer.geojson.features.filter((f) => /Polygon$/.test(f.geometry?.type ?? ""));
    return new File([JSON.stringify({ type: "FeatureCollection", features })], `${safe}.geojson`);
  }
  const r = await fetch(fetchableUrl(layer.metadata.localBytesUrl)!);
  if (!r.ok) throw new Error(`"${layer.name}" couldn't be read. Add the file to the map again.`);
  return new File([await r.blob()], /\.tiff?$/i.test(safe) ? safe : `${safe}.tif`);
}

function Picker({ id, label, hint, options, value, year, accept, onPick, onYear, onFile, busy }: {
  id: string; label: string; hint: string; options: Option[]; value: string; year?: number; accept: string;
  onPick: (key: string) => void; onYear: (y: number) => void; onFile: (f: File) => void; busy: boolean;
}) {
  const file = useRef<HTMLInputElement>(null);
  const groups = [...new Set(options.map((o) => o.group))];
  const years = options.find((o) => o.key === value)?.years;
  return (
    <div className="flex flex-col gap-1">
      <Label htmlFor={id} className="text-xs">{label}</Label>
      <div className="flex gap-2">
        <div className="min-w-0 flex-1">
          <Select id={id} value={value} onChange={(e) => onPick(e.target.value)}>
            <option value="">Choose a layer…</option>
            {groups.map((g) => (
              <optgroup key={g} label={g}>
                {options.filter((o) => o.group === g).map((o) => <option key={o.key} value={o.key}>{o.label}</option>)}
              </optgroup>
            ))}
          </Select>
        </div>
        {years?.length ? (
          <div className="w-24">
            <Select aria-label="Year" value={year} onChange={(e) => onYear(Number(e.target.value))}>
              {years.map((y) => <option key={y} value={y}>{y}</option>)}
            </Select>
          </div>
        ) : null}
        <Button type="button" variant="outline" disabled={busy} onClick={() => file.current?.click()}>
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : "Upload…"}
        </Button>
        <input ref={file} type="file" hidden accept={accept} aria-label={`Upload a file for ${label.toLowerCase()}`}
          onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) onFile(f); }} />
      </div>
      <p className="text-xs text-muted-foreground">{hint}</p>
    </div>
  );
}

export function GeidaZonalDialog({ mapControllerRef }: { mapControllerRef: RefObject<MapEngine | null> }): ReactElement {
  const open = useAppStore((s) => s.ui.rasterToolOpen === "zonal");
  const close = useAppStore((s) => s.setRasterToolOpen);
  const layers = useLayersWhen(open);
  const [projects, setProjects] = useState<ProjectItem[] | null>(null);
  const [code, setCode] = useState("");
  const [params, setParams] = useState<Param[]>([]);
  const [inputs, setInputs] = useState<Option[] | null>(null);
  const [known, setKnown] = useState<Set<string>>(new Set());
  const [vals, setVals] = useState<Record<string, unknown>>({});
  const [picked, setPicked] = useState<{ input: string; zones: string }>({ input: "", zones: "" });
  const [year, setYear] = useState<number>();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [run, setRun] = useState<Run | null>(null);
  const shown = useRef(new Set<number>());
  const scrolled = useRef(0);

  // Each time it opens: the project chosen in the Project layers panel, and the current projects.
  useEffect(() => {
    if (!open) return;
    setCode((c) => rememberedProject() || c);
    getJson<{ projects: ProjectItem[] }>("/api/projects/").then((d) => setProjects(d.projects.filter((p) => p.area)))
      .catch((e) => setError(message(e)));
    getJson<{ categories: { tools: { id: string; params: Param[] }[] }[] }>("/api/toolbox/tools/").then((d) => {
      const ps = d.categories.flatMap((c) => c.tools).find((x) => x.id === TOOL)?.params ?? [];
      setParams(ps);
      setVals((v) => ({ ...Object.fromEntries(ps.filter((p) => p.default != null).map((p) => [p.name, p.default])), ...v }));
    }).catch((e) => setError(message(e)));
  }, [open]);

  const loadInputs = useCallback(async (c: string) => {
    const [a, b] = await Promise.all([
      getJson<{ inputs: { ref: Ref; label: string; kind: string; group: string; years?: number[] }[] }>(`/api/toolbox/${c}/inputs/`),
      getJson<{ layers: { title: string; source: string }[] }>(`/api/projects/${c}/layers/`),
    ]);
    setKnown(new Set(b.layers.map((l) => `${l.title} · ${l.source}`)));
    const list = a.inputs.map((o) => ({ ...o, key: JSON.stringify(o.ref) }));
    setInputs(list);
    return list;
  }, []);

  useEffect(() => {
    if (!open || !code) return;
    let live = true;
    setInputs(null);
    setError("");
    loadInputs(code).catch((e) => live && setError(message(e)));
    return () => { live = false; };
  }, [open, code, loadInputs]);

  const options = useMemo(() => [...mapOptions(layers, known), ...(inputs ?? [])], [layers, known, inputs]);
  const rasters = options.filter((o) => o.kind === "raster");
  const zones = options.filter((o) => o.kind === "vector" && o.key !== '{"kind":"location"}');

  const send = useCallback(async (f: File): Promise<Ref> => {
    const form = new FormData();
    form.append("file", f);
    const d = await postJson<{ upload: { id: number } }>(`/api/toolbox/${code}/uploads/`, form);
    return { kind: "upload", id: d.upload.id };
  }, [code]);

  const uploadFile = async (which: "input" | "zones", f: File) => {
    if (!code) return setError("Choose a project first: files are kept with it.");
    setBusy(which);
    setError("");
    try {
      const ref = await send(f);
      const added = (await loadInputs(code)).find((o) => o.ref?.kind === "upload" && o.ref.id === ref.id);
      if (added?.kind !== (which === "input" ? "raster" : "vector")) {
        throw new Error(which === "input" ? "That file isn't a raster. Use a GeoTIFF." : "That file has no polygons.");
      }
      setPicked((p) => ({ ...p, [which]: added.key }));
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy("");
    }
  };

  // While a run is going on (also with the form closed): its progress, then its result on the map.
  const running = active(run);
  const runId = run?.id;
  useEffect(() => {
    if (!running || !runId) return;
    let live = true;
    const timer = setInterval(() => {
      getJson<{ run: Run }>(`/api/toolbox/runs/${runId}/`).then((d) => live && setRun(d.run)).catch(() => undefined);
    }, 1500);
    return () => { live = false; clearInterval(timer); };
  }, [running, runId]);

  useEffect(() => {
    if (run?.status !== "done" || shown.current.has(run.id)) return;
    shown.current.add(run.id);
    window.dispatchEvent(new Event(PROJECT_LAYERS_CHANGED));
    const out = run.outputs.find((o) => o.kind === "vector" && o.geojson);
    if (!out) return;
    getJson<GeoJSON.FeatureCollection>(fileUrl(run.id, out.geojson!))
      .then((fc) => addVectorToMap(run.name, fc, `geida:${code}/tool-${run.id}-${out.name}`, out.style, mapControllerRef.current))
      .catch(() => setError("The result is saved with the project but couldn't be put on the map. Add it from Project layers."));
  }, [run, code, mapControllerRef]);

  const start = async () => {
    const raster = rasters.find((o) => o.key === picked.input);
    const polygons = zones.find((o) => o.key === picked.zones);
    if (!code) return setError("Choose a project: the result is saved with it.");
    if (!raster) return setError("Choose a raster.");
    if (!polygons) return setError("Choose the polygons.");
    if (vals.values !== "classes" && Array.isArray(vals.stats) && !vals.stats.length) return setError("Tick at least one statistic.");
    setBusy("run");
    setError("");
    setRun(null);
    try {
      const refOf = async (o: Option) => o.ref ?? (await send(await layerFile(o.layer!)));
      const input = await refOf(raster);
      const clean = Object.fromEntries(Object.entries(vals).filter(([, v]) => v !== "" && v != null));
      const d = await postJson<{ run: Run }>(`/api/toolbox/${code}/runs/`, {
        tool: TOOL,
        params: clean,
        inputs: { input: raster.years?.length && year ? { ...input, year } : input, zones: await refOf(polygons) },
        name: name.trim() || `${raster.label} by ${polygons.label}`.slice(0, 180),
      });
      setRun(d.run);
      if (raster.layer || polygons.layer) void loadInputs(code).catch(() => undefined);
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy("");
    }
  };

  const stop = () => run && postJson<{ run: Run }>(`/api/toolbox/runs/${run.id}/cancel/`).then((d) => setRun(d.run)).catch((e) => setError(message(e)));
  const table = run?.outputs.find((o) => o.kind === "table");
  const vector = run?.outputs.find((o) => o.kind === "vector");
  const classes = vals.values === "classes";

  return (
    <Dialog open={open} onOpenChange={(next: boolean) => { if (!next) close(null); }}>
      <DialogContent className="max-h-[88vh] max-w-2xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Zonal statistics</DialogTitle>
          <DialogDescription>
            Statistics of a raster inside each polygon, or the area of each class. Runs on the GEIDA server, also for very
            large rasters. The result is saved with the project.
          </DialogDescription>
        </DialogHeader>
        <div className="flex min-w-0 flex-col gap-3">
          <div className="flex flex-col gap-1">
            <Label htmlFor="gz-project" className="text-xs">Project</Label>
            <Select id="gz-project" value={code} disabled={!projects || running}
              onChange={(e) => { setCode(e.target.value); rememberProject(e.target.value); setPicked({ input: "", zones: "" }); window.dispatchEvent(new Event(PROJECT_LAYERS_CHANGED)); }}>
              <option value="">{projects ? "Choose a project…" : "Loading projects…"}</option>
              {projects?.map((p) => <option key={p.code} value={p.code}>{p.code} · {p.title}</option>)}
            </Select>
          </div>
          {code && !inputs && !error ? <p className="flex items-center gap-2 text-xs text-muted-foreground"><Loader2 className="h-3.5 w-3.5 animate-spin" />Loading the project’s layers…</p> : null}
          <Picker id="gz-raster" label="Raster" options={rasters} value={picked.input} year={year} accept=".tif,.tiff,.img,.asc" busy={busy === "input"}
            hint="A Data Catalog layer, a project result, a GeoTIFF on this map or a file."
            onPick={(key) => { setPicked((p) => ({ ...p, input: key })); setYear(options.find((o) => o.key === key)?.years?.at(-1)); }}
            onYear={setYear} onFile={(f) => void uploadFile("input", f)} />
          <Picker id="gz-zones" label="Polygons" options={zones} value={picked.zones} accept=".geojson,.json,.gpkg,.kml,.kmz,.zip,.fgb" busy={busy === "zones"}
            hint="Drawn or loaded on this map, admin units, a project result or a file. Map layers are saved with the project’s files."
            onPick={(key) => setPicked((p) => ({ ...p, zones: key }))} onYear={() => undefined} onFile={(f) => void uploadFile("zones", f)} />
          {params.filter((p) => !p.layer_kind && !(classes && (p.name === "stats" || p.name === "percentiles"))).map((p) => (
            <div key={p.name} className="flex flex-col gap-1">
              <Label htmlFor={`gz-${p.name}`} className="text-xs">{p.label}</Label>
              {p.kind === "choice" ? (
                <Select id={`gz-${p.name}`} value={String(vals[p.name] ?? "")} onChange={(e) => setVals({ ...vals, [p.name]: e.target.value })}>
                  {p.choices?.map((c, i) => <option key={c} value={c}>{p.choice_labels?.[i] ?? c}</option>)}
                </Select>
              ) : p.kind === "multi" ? (
                <div id={`gz-${p.name}`} role="group" aria-label={p.label} className="grid grid-cols-2 gap-1 text-sm sm:grid-cols-3">
                  {p.choices?.map((c, i) => {
                    const on = (vals[p.name] as string[] | undefined) ?? [];
                    return (
                      <label key={c} className="flex items-center gap-2">
                        <input type="checkbox" checked={on.includes(c)}
                          onChange={(e) => setVals({ ...vals, [p.name]: p.choices!.filter((x) => (x === c ? e.target.checked : on.includes(x))) })} />
                        {p.choice_labels?.[i] ?? c}
                      </label>
                    );
                  })}
                </div>
              ) : (
                <Input id={`gz-${p.name}`} value={String(vals[p.name] ?? "")} onChange={(e) => setVals({ ...vals, [p.name]: e.target.value })} />
              )}
              {p.description ? <p className="text-xs text-muted-foreground">{p.description}</p> : null}
            </div>
          ))}
          <div className="flex flex-col gap-1">
            <Label htmlFor="gz-name" className="text-xs">Result name</Label>
            <Input id="gz-name" value={name} placeholder="Made from the layer names" onChange={(e) => setName(e.target.value)} />
          </div>

          {error ? <p role="alert" className="flex items-start gap-2 text-sm text-destructive"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />{error}</p> : null}
          <div className="flex items-center gap-3">
            <Button type="button" disabled={running || !!busy} onClick={() => void start()}>
              {running || busy === "run" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              {busy === "run" ? "Sending…" : "Run"}
            </Button>
            {running ? (
              <>
                <span className="text-sm text-muted-foreground" aria-live="polite">
                  {run!.stopping ? "Stopping…" : run!.status === "queued" ? "Waiting for its turn…" : run!.progress ? `Running, ${run!.progress}%` : "Running…"}
                </span>
                <Button type="button" variant="outline" disabled={run!.stopping} onClick={() => void stop()}><Square className="h-3.5 w-3.5" />Stop</Button>
                <span className="text-xs text-muted-foreground">You can close this window; it goes on.</span>
              </>
            ) : null}
          </div>
          {run?.status === "failed" ? <p role="alert" className="flex items-start gap-2 text-sm text-destructive"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />{run.error}</p> : null}
          {run?.status === "done" ? (
            <section ref={(el) => { if (el && scrolled.current !== run.id) { scrolled.current = run.id; el.scrollIntoView({ block: "nearest" }); } }}
              className="flex min-w-0 flex-col gap-2 rounded-md border p-3" aria-label="Result">
              <p className="flex items-center gap-2 text-sm font-medium"><CheckCircle2 className="h-4 w-4 text-primary" />{run.name}: added to the map</p>
              {run.report ? (
                <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5 text-xs">
                  {Object.entries(run.report).sort(([a], [b]) => REPORT.indexOf(a) - REPORT.indexOf(b)).map(([k, v]) => [<dt key={k} className="text-muted-foreground">{k}</dt>, <dd key={`${k}-v`}>{v}</dd>])}
                </dl>
              ) : null}
              {table?.rows ? (
                <div className="max-h-56 overflow-auto rounded border">
                  <table className="w-full text-xs">
                    <thead><tr>{table.columns!.map((c) => <th key={c} className="sticky top-0 whitespace-nowrap bg-muted px-2 py-1 text-start font-medium">{c}</th>)}</tr></thead>
                    <tbody>{table.rows.slice(0, 100).map((r, i) => <tr key={i} className="border-t">{r.map((v, j) => <td key={j} className="whitespace-nowrap px-2 py-1">{v}</td>)}</tr>)}</tbody>
                  </table>
                </div>
              ) : null}
              {(table?.row_count ?? 0) > 100 ? <p className="text-xs text-muted-foreground">First 100 of {table!.row_count} rows; download the CSV for all.</p> : null}
              <div className="flex gap-4 text-sm">
                {table ? <a className="inline-flex items-center gap-1 text-primary underline" href={`${fileUrl(run.id, table.file)}?download=1`}><Download className="h-3.5 w-3.5" />CSV</a> : null}
                {vector ? <a className="inline-flex items-center gap-1 text-primary underline" href={`${fileUrl(run.id, vector.file)}?download=1`}><Download className="h-3.5 w-3.5" />GeoPackage</a> : null}
              </div>
            </section>
          ) : null}
        </div>
      </DialogContent>
    </Dialog>
  );
}
