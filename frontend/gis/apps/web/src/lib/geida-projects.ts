/**
 * GEIDA: what the Analytics page shares about projects: the project chosen, calls to the GEIDA API, and putting a
 * project's vector layer on the map with its colours. Used by the Project layers panel and the zonal statistics form.
 */
import { useAppStore } from "@geolibre/core";
import type { MapEngine } from "@geolibre/map";

const STORE_KEY = "geida.analytics.project";
/** Sent on window when a project's results changed, so the Project layers panel reads its list again. */
export const PROJECT_LAYERS_CHANGED = "geida:project-layers-changed";
export const SIGNED_OUT = "Sign in to use your projects\u2019 layers.";

export interface ProjectItem {
  code: string;
  title: string;
  country_name?: string;
  area?: unknown;
}

/** Colours of a vector layer as GEIDA stores them (backend: an output's "style"). */
export interface GeidaVectorStyle {
  color?: string;
  outline?: string;
  opacity?: number;
  width?: number;
  property?: string;
  steps?: { from: number; color: string; label: string }[];
  classes?: { value: string | number; color: string; label: string }[];
}

export function rememberedProject(): string {
  try {
    const fromUrl = new URLSearchParams(window.location.search).get("project");
    return (fromUrl || localStorage.getItem(STORE_KEY) || "").toUpperCase();
  } catch {
    return "";
  }
}

export function rememberProject(code: string) {
  try {
    if (code) localStorage.setItem(STORE_KEY, code);
    else localStorage.removeItem(STORE_KEY);
  } catch {
    /* storage unavailable: the choice just isn't kept */
  }
}

async function answer<T>(r: Response): Promise<T> {
  if (r.status === 401) throw new Error(SIGNED_OUT);
  const data = (await r.json().catch(() => null)) as (T & { error?: string }) | null;
  if (!r.ok || !data) throw new Error(data?.error || `Request failed (${r.status}).`);
  return data;
}

export async function getJson<T>(url: string): Promise<T> {
  return answer<T>(await fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } }));
}

/** POST JSON or a form (file uploads) with Django's CSRF token. */
export async function postJson<T>(url: string, body?: FormData | object): Promise<T> {
  const cookie = () => /(?:^|;\s*)csrftoken=([^;]+)/.exec(document.cookie)?.[1];
  if (!cookie()) await fetch("/api/auth/csrf/", { credentials: "same-origin" });
  const form = body instanceof FormData;
  return answer<T>(
    await fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        Accept: "application/json",
        "X-CSRFToken": decodeURIComponent(cookie() ?? ""),
        ...(form ? {} : { "Content-Type": "application/json" }),
      },
      body: form ? body : JSON.stringify(body ?? {}),
    }),
  );
}

export function featuresBbox(fc: GeoJSON.FeatureCollection): [number, number, number, number] | null {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  const walk = (c: unknown): void => {
    if (!Array.isArray(c)) return;
    if (typeof c[0] === "number" && typeof c[1] === "number") {
      w = Math.min(w, c[0]); e = Math.max(e, c[0]); s = Math.min(s, c[1]); n = Math.max(n, c[1]);
      return;
    }
    c.forEach(walk);
  };
  for (const f of fc.features) {
    const g = f.geometry as { coordinates?: unknown; geometries?: { coordinates?: unknown }[] } | null;
    if (!g) continue;
    if (g.geometries) g.geometries.forEach((x) => walk(x.coordinates));
    else walk(g.coordinates);
  }
  return Number.isFinite(w) ? [w, s, e, n] : null;
}

/** Adds features as a map layer with GEIDA's colours and zooms to them. Returns the layer's id. */
export function addVectorToMap(
  name: string,
  fc: GeoJSON.FeatureCollection,
  tag: string,
  st: GeidaVectorStyle | undefined,
  map: MapEngine | null,
): string {
  const store = useAppStore.getState();
  const id = store.addGeoJsonLayer(name, fc, tag);
  const current = useAppStore.getState().layers.find((l) => l.id === id);
  if (current && st && (st.color || st.outline)) {
    const stops = st.steps?.length
      ? st.steps.map((x) => ({ value: x.from, color: x.color, label: x.label }))
      : st.classes?.map((x) => ({ value: String(x.value), color: x.color, label: x.label }));
    store.updateLayer(id, {
      style: {
        ...current.style,
        ...(st.color ? { fillColor: st.color } : {}),
        strokeColor: st.outline || st.color || current.style.strokeColor,
        ...(typeof st.opacity === "number" ? { fillOpacity: st.opacity } : {}),
        ...(typeof st.width === "number" ? { strokeWidth: st.width } : {}),
        ...(st.property && stops && (stops.length > 1 || st.classes?.length)
          ? {
              vectorStyleMode: st.steps?.length ? ("graduated" as const) : ("categorized" as const),
              vectorStyleProperty: st.property,
              vectorStyleClassCount: stops.length,
              vectorStyleStops: stops,
            }
          : {}),
      },
    });
  }
  const b = featuresBbox(fc);
  if (b) map?.fitBounds(b);
  return id;
}
