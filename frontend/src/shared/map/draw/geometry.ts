/** Shapes drawn on a map with the drawing toolbox, and their geometry. No map library here. */
import type { Geometry, MultiPolygon, Position } from "geojson";

export type LngLat = [number, number];
export type DrawTool = "pin" | "line" | "polygon" | "rectangle" | "circle";
/**
 * What the user drew, as they can edit it: the point of a pin, the points of a line, the corners of a polygon
 * (not closed), two opposite corners of a rectangle, or the centre of a circle and a point on its edge.
 * `open` while it is being drawn.
 */
export type Shape = { tool: DrawTool; coords: LngLat[]; open?: boolean };

const RAD = Math.PI / 180, EARTH_KM = 6371.0088;
export const MIN_POINTS: Record<DrawTool, number> = { pin: 1, line: 2, polygon: 3, rectangle: 2, circle: 2 };
export const isArea = (t: DrawTool) => t === "polygon" || t === "rectangle" || t === "circle";
export const isComplete = (s: Shape) => s.coords.length >= MIN_POINTS[s.tool];

/** Longitude back in -180 to 180 (the map can be panned round the world); 6 decimals, about 10 cm. */
export function roundLngLat([lng, lat]: LngLat): LngLat {
  const x = Math.abs(lng) > 180 ? ((((lng + 180) % 360) + 360) % 360) - 180 : lng;
  return [Number(x.toFixed(6)), Number(Math.max(-90, Math.min(90, lat)).toFixed(6))];
}

/** Great-circle length of a line in km. */
export function lineKm(c: LngLat[]) {
  let km = 0;
  for (let i = 1; i < c.length; i++) {
    const [a, b] = [c[i - 1], c[i]];
    const h = Math.sin((b[1] - a[1]) * RAD / 2) ** 2 + Math.cos(a[1] * RAD) * Math.cos(b[1] * RAD) * Math.sin((b[0] - a[0]) * RAD / 2) ** 2;
    km += 2 * EARTH_KM * Math.asin(Math.min(1, Math.sqrt(h)));
  }
  return km;
}

/** Area inside a ring in km², on a sphere. */
export function ringKm2(c: LngLat[]) {
  let sum = 0;
  for (let i = 0; i < c.length; i++) {
    const [a, b] = [c[i], c[(i + 1) % c.length]];
    sum += (b[0] - a[0]) * RAD * (2 + Math.sin(a[1] * RAD) + Math.sin(b[1] * RAD));
  }
  return Math.abs(sum * EARTH_KM * EARTH_KM / 2);
}

function circleRing(centre: LngLat, edge: LngLat, n = 64): LngLat[] {
  const d = lineKm([centre, edge]) / EARTH_KM, lat = centre[1] * RAD, lng = centre[0] * RAD;
  return Array.from({ length: n }, (_, i) => {
    const b = (2 * Math.PI * i) / n;
    const y = Math.asin(Math.sin(lat) * Math.cos(d) + Math.cos(lat) * Math.sin(d) * Math.cos(b));
    const x = lng + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(lat), Math.cos(d) - Math.sin(lat) * Math.sin(y));
    return [Number((x / RAD).toFixed(6)), Number((y / RAD).toFixed(6))];
  });
}
const corners = ([a, b]: LngLat[]): LngLat[] => [a, [b[0], a[1]], b, [a[0], b[1]]];

/** The points to draw, in order: the outline of an area (not closed), or the line or point itself. */
export function outline(s: Shape): LngLat[] {
  if (s.coords.length < 2) return s.coords;
  return s.tool === "rectangle" ? corners(s.coords) : s.tool === "circle" ? circleRing(s.coords[0], s.coords[1]) : s.coords;
}

/** The points the user can drag: corners, or a circle's centre and edge. */
export const handles = (s: Shape): LngLat[] => (s.tool === "rectangle" && s.coords.length === 2 ? corners(s.coords) : s.coords);

/** The shape with one handle moved. A circle's centre takes the circle along; a rectangle stays one. */
export function moveHandle(s: Shape, i: number, to: LngLat): Shape {
  if (s.tool === "rectangle" && s.coords.length === 2) return { ...s, coords: [corners(s.coords)[(i + 2) % 4], to] };
  if (s.tool === "circle" && i === 0 && s.coords.length === 2) {
    const [c, e] = s.coords;
    return { ...s, coords: [to, [e[0] + to[0] - c[0], e[1] + to[1] - c[1]]] };
  }
  return { ...s, coords: s.coords.map((c, k) => (k === i ? to : c)) };
}

/** Places between two points of a finished line or polygon where a new point can be pulled out. */
export function midpoints(s: Shape): { after: number; at: LngLat }[] {
  if (s.open || (s.tool !== "line" && s.tool !== "polygon")) return [];
  const n = s.coords.length, last = s.tool === "polygon" ? n : n - 1;
  return Array.from({ length: Math.max(0, last) }, (_, i) => {
    const a = s.coords[i], b = s.coords[(i + 1) % n];
    return { after: i, at: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] as LngLat };
  });
}
export const insertPoint = (s: Shape, after: number, at: LngLat): Shape => ({ ...s, coords: [...s.coords.slice(0, after + 1), at, ...s.coords.slice(after + 1)] });
/** Without one point, or null when too few would be left. */
export function removePoint(s: Shape, i: number): Shape | null {
  if ((s.tool !== "line" && s.tool !== "polygon") || s.coords.length <= MIN_POINTS[s.tool]) return null;
  return { ...s, coords: s.coords.filter((_, k) => k !== i) };
}

/** Whether a place is inside an area shape. */
export function contains(s: Shape, [x, y]: LngLat) {
  if (!isArea(s.tool) || !isComplete(s)) return false;
  const r = outline(s);
  let inside = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [a, b] = [r[i], r[j]];
    if (a[1] > y !== b[1] > y && x < ((b[0] - a[0]) * (y - a[1])) / (b[1] - a[1]) + a[0]) inside = !inside;
  }
  return inside;
}

const closed = (r: LngLat[]): Position[] => [...r, r[0]];
/** The finished areas as one GeoJSON geometry, or null when there is none. */
export function toMultiPolygon(shapes: Shape[]): MultiPolygon | null {
  const areas = shapes.filter((s) => isArea(s.tool) && isComplete(s));
  return areas.length ? { type: "MultiPolygon", coordinates: areas.map((s) => [closed(outline(s))]) } : null;
}
/** Editable polygons from a geometry; null when it can't be edited by hand (holes, or more than `max` points). */
export function fromGeometry(g: Geometry | null, max = 300): Shape[] | null {
  const polys = g?.type === "Polygon" ? [g.coordinates] : g?.type === "MultiPolygon" ? g.coordinates : [];
  if (!polys.length || polys.some((p) => p.length !== 1) || polys.reduce((n, p) => n + p[0].length, 0) > max) return null;
  return polys.map((p) => ({ tool: "polygon", coords: p[0].slice(0, -1).map(([x, y]) => [x, y] as LngLat) }));
}

export const fmtKm = (km: number) => `${km < 10 ? km.toFixed(2) : km.toFixed(1)} km`;
export const fmtKm2 = (km2: number) => (km2 < 1 ? `${(km2 * 100).toFixed(1)} ha` : `${km2.toLocaleString("en", { maximumFractionDigits: km2 < 100 ? 1 : 0 })} km²`);
/** Size of what is drawn: total area, or length. Overlapping areas count twice here; the server joins them. */
export function measure(shapes: Shape[]) {
  const done = shapes.filter(isComplete);
  const km2 = done.filter((s) => isArea(s.tool)).reduce((a, s) => a + ringKm2(outline(s)), 0);
  const km = done.filter((s) => s.tool === "line").reduce((a, s) => a + lineKm(s.coords), 0);
  return [km2 ? fmtKm2(km2) : "", km ? fmtKm(km) : ""].filter(Boolean).join(" · ");
}
