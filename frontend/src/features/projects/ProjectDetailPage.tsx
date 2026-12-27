import type * as maplibregl from "maplibre-gl";
import { BadgeCheck, CheckCircle2, ChevronLeft, FileBarChart, FileText, FlaskConical, History, LayoutDashboard, Lock, Map as MapIcon, MoreVertical, Pencil, Send, Target, Trash2, Undo2, Users, Wrench } from "lucide-react";
import React, { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useNavigationType, useParams, useSearchParams } from "react-router-dom";

import { api, ApiError } from "@/shared/api/client";
import { useAuth } from "@/features/auth/AuthContext";
import type { PrintContext } from "@/features/print/layout";
import { useConfirm } from "@/shared/components/Confirm";
import { useToast } from "@/shared/components/Toasts";
import { useBodyClass, useTitle } from "@/shared/lib/dom";
import { applyVectorOverride, DEFAULT_STYLES, loadStyles, saveStyles, type LayerStyles } from "@/features/projects/layerStyle";
import { legendSwatches } from "@/features/projects/vectorStyle";
import { InfoTip } from "@/shared/components/InfoTip";
import { label, StatusChip, VisibilityTag, useMeta, useProject, useSetProject } from "@/features/projects/data";
import { ProjectMap } from "@/features/projects/ProjectMap";
import type { Evidence, Project, RunOutput, Visibility } from "@/features/projects/types";
import { AnalysesTab } from "@/features/projects/workspace/AnalysesTab";
import { ACTIVE, type EvidenceAction, fileUrl, STAGE_PHASE, useEvidence, useReviewEvidence, useRun, useRuns } from "@/features/projects/workspace/data";
import { DrawToolbox } from "@/shared/map/draw/DrawToolbox";
import { maplibreSurface } from "@/shared/map/draw/surface";
import { useDraw, type DrawTask } from "@/shared/map/draw/useDraw";
import { useMapCursor } from "@/features/projects/workspace/mapCursor";
import { LayerPanel, TableDrawer } from "@/features/projects/workspace/MapOverlays";
import { AnimationCard, effectiveLegend, isVectorTiles, legendNumber, useSatelliteLayers, useSatelliteTiles, type SatState } from "@/features/projects/workspace/satellite";
import type { TableOut } from "@/features/projects/workspace/RunParts";
import { useToolResults } from "@/features/projects/workspace/toolResults";
import { ToolboxView } from "@/features/toolbox/ToolboxView";
import { ActivityTab, DocumentsTab, EvidenceTab, OverviewTab, ResultsTab } from "@/features/projects/workspace/Tabs";
import { ReportsTab } from "@/features/projects/workspace/ReportsTab";

// The export composer (and GeoLibre's print engine behind it) loads on first use.
const PrintDialog = lazy(() => import("@/features/print/PrintDialog"));

const TABS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "results", label: "Results", icon: Target },
  { id: "analyses", label: "Analyses", icon: FlaskConical },
  { id: "toolbox", label: "Toolbox", icon: Wrench },
  { id: "evidence", label: "Evidence", icon: BadgeCheck },
  { id: "reports", label: "Reports", icon: FileBarChart },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "activity", label: "Activity", icon: History },
] as const;
type TabId = (typeof TABS)[number]["id"];

/** Phones and tablets: the map is above the panel, so once it is scrolled out of view a button leads back to it. */
function BackToMap({ box }: { box: React.RefObject<HTMLDivElement | null> }) {
  const [away, setAway] = useState(false);
  useEffect(() => {
    if (!box.current) return;
    const seen = new IntersectionObserver(([x]) => setAway(!x.isIntersecting), { rootMargin: "-120px 0px 0px" });
    seen.observe(box.current);
    return () => seen.disconnect();
  }, [box]);
  if (!away) return null;
  return <button type="button" className="btn btn-dark pw-to-map" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}><MapIcon aria-hidden="true" />Map</button>;
}

/**
 * Project workspace: header, icon rail, one side panel, and a single persistent map.
 * Tabs, the open categories, run, tool and report, and the map's position live in the URL
 * (?tab=analyses&phase=…&category=terrain&run=12&map=9.25_2.53_34.66), so a refresh, Back and shared links show the same view.
 */
export default function ProjectDetailPage() {
  const { code = "" } = useParams();
  const meta = useMeta();
  const q = useProject(code);
  const [params, setParams] = useSearchParams();
  useBodyClass("page-project");
  useTitle(code);

  // step: adds a step to the browser's history, so Back returns to the view before.
  const setParam = (patch: Record<string, string | null>, step = false) => {
    // From the address itself: two changes can come before the page renders again (e.g. the map settling after a click).
    const next = new URLSearchParams(window.location.search);
    const before = next.toString();
    for (const [k, v] of Object.entries(patch)) (v == null || v === "" ? next.delete(k) : next.set(k, v));
    // A step (a result, tool or report opened) starts at the top; anything else keeps the page where it is.
    if (next.toString() !== before) setParams(next, { replace: !step, preventScrollReset: !step });
  };

  if (q.isPending) return <div className="pw-loading muted">Loading…</div>;
  if (q.isError || !q.data) {
    return <div className="section"><div className="wrap"><h1>Project not found</h1><p className="muted">It may be a draft you can't see.</p><Link className="text-link" to="/projects">Back to projects</Link></div></div>;
  }
  return <Workspace p={q.data} params={params} setParam={setParam} meta={meta.data} />;
}

/** A tile URL template for another period (GEIDA's tile route carries it as ?year=). */
const withPeriod = (url: string, y: number | string) =>
  /[?&]year=/.test(url) ? url.replace(/([?&]year=)[^&]*/, `$1${encodeURIComponent(String(y))}`) : url;

function Workspace({ p, params, setParam, meta }: {
  p: Project; params: URLSearchParams; setParam: (patch: Record<string, string | null>, step?: boolean) => void; meta: ReturnType<typeof useMeta>["data"];
}) {
  const toast = useToast();
  const runs = useRuns(p.code);
  const evidence = useEvidence(p.code);
  const reviewEv = useReviewEvidence(p.code);

  // The old Data catalog tab: its layers are now listed in the Analyses categories.
  const tabParam = params.get("tab") === "satellite" ? "analyses" : params.get("tab");
  const tab = (TABS.some((t) => t.id === tabParam) ? tabParam : "overview") as TabId;
  // The toolbox stays mounted once opened (engine, inputs and run history survive tab changes).
  const [toolboxSeen, setToolboxSeen] = useState(tab === "toolbox");
  if (tab === "toolbox" && !toolboxSeen) setToolboxSeen(true);
  const phase = params.get("phase") ?? STAGE_PHASE[p.stage] ?? "preparation";
  const idParam = (k: string) => (/^\d+$/.test(params.get(k) ?? "") ? Number(params.get(k)) : null);
  const popped = useNavigationType() === "POP";
  const { key: step } = useLocation();
  const runId = params.get("run") ? Number(params.get("run")) : null;
  const run = useRun(runId).data;

  const [showArea, setShowArea] = useState(true);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [table, setTable] = useState<TableOut | null>(null);
  const mapBox = useRef<HTMLDivElement>(null);
  const [mapRef, setMapRef] = useState<maplibregl.Map | null>(null);
  const [printing, setPrinting] = useState(false);
  const showPlace = useMapCursor(mapRef);
  // What a run form asks to be drawn, with the drawing toolbox on the map.
  const [drawTask, setDrawTask] = useState<DrawTask | null>(null);
  const draw = useDraw(drawTask);
  const surface = useMemo(() => (mapRef ? maplibreSurface(mapRef) : null), [mapRef]);
  const [sat, setSat] = useState<SatState>({});
  const tools = useToolResults();
  const [styles, setStyles] = useState<LayerStyles>(() => loadStyles(p.code));
  useEffect(() => saveStyles(p.code, styles), [p.code, styles]);
  const satGroups = useSatelliteLayers(p.code, !!p.area).data ?? [];
  const satLayers = satGroups.flatMap((g) => g.layers);
  // Vector tile layers (PMTiles) are read by the map itself; the rest go through GEIDA's tile route.
  const vtLayers = satLayers.filter((l) => sat[l.id] && isVectorTiles(l));
  const satTiles = useSatelliteTiles(p.code, Object.fromEntries(Object.entries(sat).filter(([id]) => !vtLayers.some((l) => l.id === id))));
  const vectorTiles = vtLayers.map((l) => ({
    id: l.id, url: l.pmtiles!.url.replace(/\{year\}/g, String(sat[l.id].year ?? l.year ?? "")), def: l.pmtiles!,
    opacity: sat[l.id].opacity, threshold: sat[l.id].threshold, attribution: l.attribution,
  }));
  // MapLibre needs absolute tile URLs; GEIDA's tile route is relative to the site. (Not new URL(): it would escape {z}/{x}/{y}.)
  const rasters = satTiles.filter((t) => t.query.data).map((t) => ({
    id: t.id, tiles: t.query.data!.tiles.map((u) => (u.startsWith("/") ? window.location.origin + u : u)), opacity: t.opacity,
    attribution: t.query.data!.attribution, minzoom: t.query.data!.minzoom, maxzoom: t.query.data!.maxzoom ?? undefined,
    // Next frames of a playing time series: the same tile route with another period.
    preload: (t.preload ?? []).map((y) => t.query.data!.tiles.map((u) => withPeriod(u.startsWith("/") ? window.location.origin + u : u, y))),
  }));
  const satErrors = Object.fromEntries(satTiles.filter((t) => t.query.error).map((t) => [t.id, (t.query.error as Error).message]));
  // Loading = fetching the tile URL, or the map still drawing that layer's tiles.
  const [tilesLoading, setTilesLoading] = useState<Set<string>>(() => new Set());
  const satLoading = new Set([...satTiles.filter((t) => t.query.isFetching).map((t) => t.id), ...[...tilesLoading].filter((id) => sat[id])]);
  const { user } = useAuth();

  const openRun = (id: number | null) => {
    setHidden(new Set()); setTable(null);
    setParam({ run: id == null ? null : String(id), ...(id != null ? { tab: "analyses" } : {}) }, id != null && id !== runId);
  };
  const go = (t: string) => setParam({ tab: t === "overview" ? null : t });
  const review = async (e: Evidence, a: EvidenceAction) => {
    try {
      await reviewEv(e, a);
      if (a === "undo") toast("Decision removed. You can accept or reject this result again.", "success");
    } catch (err) { toast(err instanceof ApiError ? err.message : "Couldn't update the evidence.", "error"); }
  };

  // Map overlays from the open run. Rasters: the first one is on by default, the rest off.
  const outs = run?.status === "done" ? run.outputs ?? [] : [];
  // Raster results show on the map like image outputs (their PNG preview and legend).
  const imgs = outs.filter((o): o is Extract<RunOutput, { type: "image" | "raster" }> => o.type === "image" || o.type === "raster");
  const vecs = outs.filter((o): o is Extract<RunOutput, { type: "vector" }> => o.type === "vector");
  const isHidden = (name: string) => hidden.has(name) !== (imgs.findIndex((o) => o.name === name) > 0);
  const toggle = (name: string) => setHidden((h) => { const n = new Set(h); n.has(name) ? n.delete(name) : n.add(name); return n; });
  const runImages = useMemo(() => imgs.filter((o) => !isHidden(o.name)).map((o) => ({ id: `${run!.id}-${o.name}`, url: fileUrl(run!.id, o.file), bounds: o.bounds, opacity: styles.images[o.name]?.opacity })), [run, hidden, styles.images]);
  // Toolbox results join the analysis outputs on the map (newest on top).
  const toolImages = tools.layers.filter((l) => l.kind === "raster" && l.visible && l.bounds).map((l) => ({ id: `tool-${l.id}`, url: l.url, bounds: l.bounds!, opacity: l.opacity }));
  const toolVectors = tools.layers.filter((l) => l.kind === "vector" && l.visible).map((l) => ({ id: `tool-${l.id.replace(":", "-")}`, url: l.url, title: l.name, style: l.style ? { ...l.style, opacity: l.opacity * (l.style.opacity ?? 0.75) / 0.85, lineOpacity: l.opacity } : { color: l.color, outline: l.color, opacity: l.opacity * 0.35, lineOpacity: l.opacity, width: 2, radius: 5 } }));
  const images = [...toolImages, ...runImages];
  const vectors = useMemo(() => vecs.filter((o) => !isHidden(o.name)).map((o) => ({ id: `${run!.id}-${o.name}`, url: fileUrl(run!.id, o.file), style: applyVectorOverride(o.style, styles.vectors[o.name]), title: o.title })), [run, hidden, styles.vectors]);
  // The area's default tint would shift a result's colours away from its legend: with results on the map only the
  // outline shows (a fill the user has chosen stays).
  const areaStyle = (images.length || rasters.length) && styles.area.fillOpacity === DEFAULT_STYLES.area.fillOpacity ? { ...styles.area, fillOpacity: 0 } : styles.area;
  const hiddenNow = new Set([...imgs, ...vecs].map((o) => o.name).filter(isHidden));

  const proposed = (evidence.data ?? []).filter((e) => e.status === "proposed").length;
  const active = (runs.data ?? []).filter((r) => ACTIVE.has(r.status)).length;
  const badge: Partial<Record<TabId, number>> = { evidence: proposed, analyses: active || undefined, results: p.indicators.length || undefined };
  const canReview = p.permissions.can_review || p.permissions.can_edit;
  // Results that reach beyond the area (e.g. a road profile) zoom the map out to show all of them.
  const reach = outs.flatMap((o) => ((o.type === "raster" || o.type === "vector") && o.fit ? [o.fit] : []));
  const fit = (reach.length && p.area?.bbox ? [p.area.bbox, ...reach].reduce((a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])] as typeof a) : p.area?.bbox) ?? meta?.countries.find((c) => c.iso3 === p.country_iso3)?.bbox ?? null;
  const current = TABS.find((t) => t.id === tab)!;

  // What the export starts from: the layers on the map now, and where their data comes from.
  // Satellite layers: the first continuous one becomes the print colour bar, the rest legend entries.
  const satOn = satLayers.filter((l) => sat[l.id] && (rasters.some((r) => r.id === l.id) || isVectorTiles(l)));
  // Legends as drawn now, with the user's palettes and ranges.
  const satLg = (id: string) => effectiveLegend(satLayers.find((l) => l.id === id)!, sat[id]);
  const rampLayer = satOn.find((l) => l.legend?.type === "ramp");
  const rampLg = rampLayer ? satLg(rampLayer.id) : undefined;
  const ramp = rampLayer && rampLg?.type === "ramp"
    ? { colors: rampLg.palette, min: legendNumber(rampLg.min), max: legendNumber(rampLg.max), label: `${rampLayer.name}${rampLg.unit && !rampLayer.name.includes(rampLg.unit) ? ` (${rampLg.unit})` : ""}${sat[rampLayer.id].year ? `, ${sat[rampLayer.id].year}` : ""}` }
    : null;
  const satLegend = satOn.filter((l) => l !== rampLayer && l.legend).map((l) => {
    const lg = satLg(l.id)!;
    return {
      id: `sat-${l.id}`,
      name: `${l.name}${sat[l.id].year ? ` (${sat[l.id].year})` : ""}`,
      swatches: lg.type === "classes"
        ? lg.items.map(([color, label]) => ({ color, label }))
        : [{ color: lg.palette[0], label: lg.min }, { color: lg.palette[lg.palette.length - 1], label: `${lg.max} ${lg.unit ?? ""}`.trim() }],
    };
  });
  const legend = [
    ...(showArea && p.area ? [{ id: "area", name: "Area of influence", swatches: [{ color: styles.area.color }] }] : []),
    ...satLegend,
    ...tools.layers.filter((l) => l.visible).map((l) => ({
      id: l.id, name: l.name,
      swatches: l.legend.length ? l.legend.slice(0, 12).map((it) => ({ color: it.color, label: it.label })) : [{ color: l.color ?? "#1f77b4" }],
    })),
    ...imgs.filter((o) => !isHidden(o.name)).map((o) => ({ id: `img-${o.name}`, name: o.title, swatches: o.legend.map((l) => ({ color: l.color, label: l.label })) })),
    ...vecs.filter((o) => !isHidden(o.name)).map((o) => ({ id: `vec-${o.name}`, name: o.title, swatches: legendSwatches(applyVectorOverride(o.style, styles.vectors[o.name])) })),
  ];
  const printContext = (): PrintContext => {
    const styleSources = Object.values(mapRef?.getStyle().sources ?? {}) as { attribution?: string }[];
    const strip = (html: string) => new DOMParser().parseFromString(html, "text/html").body.textContent ?? "";
    return {
      title: p.title,
      subtitle: [p.country_name, run?.status === "done" && (imgs.length || vecs.length) ? run.module_title : "", ...satOn.map((l) => l.name)].filter(Boolean).join(" · "),
      code: p.code,
      country: p.country_name,
      author: user?.full_name || user?.username || "",
      sources: [
        ...(p.area ? ["Area of influence: GEIDA project record"] : []),
        ...(run?.status === "done" && (imgs.length || vecs.length) ? (run.datasets ?? []).map((d) => d.citation || d.title) : []),
        ...styleSources.map((src) => strip(src.attribution ?? "")),
      ],
    };
  };

  return (
    <div className="pw">
      <div className="pw-body">
        <nav className="pw-rail" aria-label="Project sections">
          {TABS.map((t) => (
            <button key={t.id} type="button" className="pw-rail-btn" aria-current={tab === t.id ? "page" : undefined} onClick={() => go(t.id)}>
              <t.icon aria-hidden="true" />
              <span>{t.label}</span>
              {badge[t.id] ? <em className={t.id === "evidence" || t.id === "analyses" ? "is-hot" : ""}>{badge[t.id]}</em> : null}
            </button>
          ))}
        </nav>

        <aside className="pw-panel" aria-label={current.label}>
          <Header p={p} meta={meta} />
          <div className="pw-panel-body">
          {!(tab === "analyses" && runId != null) && <h2 className="pw-panel-title">{current.label}</h2>}
          {tab === "overview" && <OverviewTab p={p} meta={meta} runs={runs.data ?? []} evidence={evidence.data ?? []} go={go} />}
          {tab === "results" && <ResultsTab p={p} meta={meta} onFindModule={(cri) => setParam({ tab: "analyses", q: cri, run: null })} />}
          {tab === "analyses" && (p.area ? (
            <AnalysesTab project={p} meta={meta} phase={phase} setPhase={(v) => setParam({ phase: v })}
              open={params.get("category")} setOpen={(v) => setParam({ category: v })}
              query={params.get("q") ?? ""} setQuery={(v) => setParam({ q: v })}
              runId={runId} openRun={openRun} onReview={review} onOpenTable={setTable} onPlace={showPlace} setDraw={setDrawTask}
              layers={satLayers}
              renderAnimation={(l) => <AnimationCard key={l.id} layer={l} on={sat} setOn={setSat} error={satErrors[l.id]} loading={satLoading.has(l.id)} />} />
          ) : <p className="muted">Analyses need an area of influence. {p.permissions.can_edit && <Link className="text-link" to={`/projects/${p.code}/edit`}>Add one</Link>}</p>)}
          {tab === "toolbox" && !p.area && <p className="muted">The toolbox works on the area of influence. {p.permissions.can_edit && <Link className="text-link" to={`/projects/${p.code}/edit`}>Add one</Link>}</p>}
          {toolboxSeen && p.area && (
            <div hidden={tab !== "toolbox"}>
              <ToolboxView code={p.code} canRun={p.permissions.can_run} shown={tools.layers}
                onShow={tools.add} onHide={tools.remove} onRunDeleted={tools.removeRun}
                at={{ view: params.get("view"), category: params.get("toolcat"), tool: params.get("tool"), result: idParam("result") }}
                go={(to, step) => setParam({
                  ...("view" in to ? { view: to.view ?? null } : {}), ...("category" in to ? { toolcat: to.category ?? null } : {}),
                  ...("tool" in to ? { tool: to.tool ?? null } : {}), ...("result" in to ? { result: to.result == null ? null : String(to.result) } : {}),
                }, step)} />
            </div>
          )}
          {tab === "evidence" && <EvidenceTab items={evidence.data ?? []} meta={meta} canReview={canReview} onReview={review} onOpenRun={(id) => openRun(id)} />}
          {tab === "reports" && <ReportsTab p={p} open={params.get("report") === "new" ? "new" : idParam("report")}
            setOpen={(id, step) => setParam({ report: id == null ? null : String(id) }, step)} />}
          {tab === "documents" && <DocumentsTab p={p} meta={meta} />}
          {tab === "activity" && <ActivityTab p={p} />}
          </div>
        </aside>

        <div className="pw-map" ref={mapBox}>
          <ProjectMap area={showArea ? p.area?.geometry ?? null : null} fitBbox={fit} images={images} vectors={[...toolVectors, ...vectors]} rasters={rasters} vectorTiles={vectorTiles} areaStyle={areaStyle} onRastersLoading={setTilesLoading}
            view={params.get("map")} onView={(v) => setParam({ map: v })} viewFor={runId} viewStep={popped ? step : null}
            drawing={!!draw.tool} onMap={setMapRef} onExport={() => setPrinting(true)}>
            <LayerPanel showArea={showArea} onToggleArea={() => setShowArea((v) => !v)} run={run} hidden={hiddenNow} onToggle={toggle} onClearRun={() => openRun(null)}
              styles={styles} setStyles={setStyles} satLayers={satLayers.filter((l) => sat[l.id])} sat={sat} setSat={setSat} satLoading={satLoading}
              tools={tools.layers} onToolPatch={tools.patch} onToolRemove={tools.remove} />
            <DrawToolbox surface={surface} d={draw} />
            <BackToMap box={mapBox} />
            {table && <TableDrawer table={table} onClose={() => setTable(null)} />}
            {satLayers.filter((l) => sat[l.id]?.series && rasters.some((r) => r.id === l.id)).map((l) => (
              <div key={l.id} className="pmap-date" aria-live="polite"><span>{l.name}</span><strong>{String(sat[l.id].year ?? "")}</strong></div>
            ))}
          </ProjectMap>
          {printing && mapRef && (
            <Suspense fallback={null}>
              <PrintDialog map={mapRef} code={p.code} context={printContext()} legend={legend} areaBbox={p.area?.bbox ?? null}
                countryBbox={meta?.countries.find((c) => c.iso3 === p.country_iso3)?.bbox ?? null} ramp={ramp} onClose={() => setPrinting(false)} />
            </Suspense>
          )}
        </div>
      </div>
    </div>
  );
}

/** The ⋮ menu of project actions (edit, submit, return, publish, delete); hidden when the user can do none. */
function ActionsMenu({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const items = React.Children.toArray(children).filter(Boolean);
  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !box.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    box.current?.querySelector<HTMLElement>("[role=menuitem]:not([disabled])")?.focus();
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", close); };
  }, [open]);
  if (!items.length) return null;
  return (
    <div className="pw-menu" ref={box} onClick={(e) => { if ((e.target as HTMLElement).closest("[role=menuitem]")) setOpen(false); }}>
      <button type="button" className="icon-btn icon-btn-xs pw-menu-btn" aria-haspopup="menu" aria-expanded={open} aria-label="Project actions" title="Project actions"
        onClick={() => setOpen((v) => !v)}><MoreVertical aria-hidden="true" /></button>
      {open && <div className="pw-menu-list" role="menu" aria-label="Project actions">{items}</div>}
    </div>
  );
}

function MenuButton({ icon: Icon, danger, disabled, hint, onClick, children }: {
  icon: React.ComponentType<{ "aria-hidden"?: boolean | "true" }>; danger?: boolean; disabled?: boolean; hint?: string; onClick: () => void; children: React.ReactNode;
}) {
  return (
    <button type="button" role="menuitem" className={`pw-menu-item${danger ? " is-danger" : ""}`} disabled={disabled} title={hint || undefined} onClick={onClick}>
      <Icon aria-hidden="true" /><span>{children}{disabled && hint && <small>{hint}</small>}</span>
    </button>
  );
}

/** Project identity, status and workflow actions, pinned at the top of the side panel. */
function Header({ p, meta }: { p: Project; meta: ReturnType<typeof useMeta>["data"] }) {
  const setProject = useSetProject();
  const navigate = useNavigate();
  const toast = useToast();
  const confirm = useConfirm();
  const [returning, setReturning] = useState(false);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const perms = p.permissions;

  async function act(action: "submit" | "return" | "publish", body: object = {}) {
    setBusy(true);
    try {
      const res = await api<{ project: Project }>(`/api/projects/${p.code}/${action}/`, { method: "POST", body });
      setProject(res.project);
      setReturning(false); setComment("");
      toast({ submit: "Submitted for review.", return: "Returned to the owner.", publish: "Published." }[action], "success");
    } catch (e) {
      toast(e instanceof ApiError ? e.message : "Couldn't do that.", "error");
    } finally { setBusy(false); }
  }
  async function setVisibility(visibility: Visibility) {
    const shared = visibility === "shared", when = p.status === "published" ? "" : " once it is published";
    if (!(await confirm({
      title: shared ? `Share ${p.code} with GEIDA users?` : `Make ${p.code} private?`,
      message: shared ? `Anyone signed in to GEIDA will be able to view the project, its analyses and reports${when}. They can't edit it.`
        : "Only the owner, reviewers and administrators will see it. Report links that were already shared keep working until they are revoked in Reports.",
      confirmLabel: shared ? "Share" : "Make private",
    }))) return;
    setBusy(true);
    try {
      const res = await api<{ project: Project }>(`/api/projects/${p.code}/visibility/`, { method: "POST", body: { visibility } });
      setProject(res.project);
      toast(shared ? `Shared with GEIDA users${when}.` : "The project is private.", "success");
    } catch (e) {
      toast(e instanceof ApiError ? e.message : "Couldn't do that.", "error");
    } finally { setBusy(false); }
  }
  async function remove() {
    if (!(await confirm({ title: `Delete the draft ${p.code}?`, message: "The project, its area of influence, results framework and analyses are removed. This can't be undone.", confirmLabel: "Delete draft", tone: "danger" }))) return;
    await api(`/api/projects/${p.code}/`, { method: "DELETE" });
    toast(`${p.code} deleted.`, "success");
    navigate("/projects");
  }

  return (
    <header className="pw-head">
      <div className="pw-head-title">
        <div className="pw-head-line">
          <Link className="icon-btn icon-btn-xs" to="/projects" aria-label="Back to projects" title="Projects"><ChevronLeft aria-hidden="true" /></Link>
          <span className="pw-code">{p.code}</span><StatusChip status={p.status} />
          {p.status === "review" && (
            <InfoTip label="What does under review mean?">
              {perms.can_review ? <span>Check the submitted project, then publish it or return it with a comment.</span> : <>
                <span>A reviewer is checking it. They will publish it, or return it to you with a comment.</span>
                <span>You can't edit the project until then, but you can still run analyses and make reports.</span>
              </>}
              {p.submitted_at && <span className="muted">Submitted on {new Date(p.submitted_at).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}.</span>}
            </InfoTip>
          )}
          <ActionsMenu>
            {perms.can_edit && <Link role="menuitem" className="pw-menu-item" to={`/projects/${p.code}/edit`}><Pencil aria-hidden="true" />Edit project</Link>}
            {perms.can_submit && <MenuButton icon={Send} disabled={busy || p.missing_to_submit.length > 0} hint={p.missing_to_submit.length ? "Complete the project first" : ""} onClick={() => act("submit")}>Submit for review</MenuButton>}
            {perms.can_return && <MenuButton icon={Undo2} disabled={busy} onClick={() => setReturning((v) => !v)}>Return to owner</MenuButton>}
            {perms.can_publish && <MenuButton icon={CheckCircle2} disabled={busy || p.missing_to_submit.length > 0} hint={p.missing_to_submit.length ? "Complete the project first" : ""} onClick={() => act("publish")}>Publish</MenuButton>}
            {perms.can_set_visibility && (p.visibility === "shared"
              ? <MenuButton icon={Lock} disabled={busy} onClick={() => setVisibility("private")}>Make private</MenuButton>
              : <MenuButton icon={Users} disabled={busy} onClick={() => setVisibility("shared")}>Share with GEIDA users</MenuButton>)}
            {perms.can_delete && <MenuButton icon={Trash2} danger onClick={remove}>Delete draft</MenuButton>}
          </ActionsMenu>
        </div>
        <h1 title={p.title}>{p.title}</h1>
        <p className="muted small">{p.country_name} · {label(meta?.sectors, p.sector) || "Sector not set"} · {p.stage ? label(meta?.stages, p.stage) : "Stage not set"}</p>
        {perms.can_set_visibility && <VisibilityTag project={p} long />}
      </div>
      {returning && (
        <form className="return-box pw-return" onSubmit={(e) => { e.preventDefault(); act("return", { comment }); }}>
          <label htmlFor="ret">What needs changing?</label>
          <textarea id="ret" className="input" rows={3} value={comment} onChange={(e) => setComment(e.target.value)} required />
          <div><button className="btn btn-dark btn-sm" disabled={busy || !comment.trim()}>Return to owner</button> <button type="button" className="btn btn-outline btn-sm" onClick={() => setReturning(false)}>Cancel</button></div>
        </form>
      )}
    </header>
  );
}
