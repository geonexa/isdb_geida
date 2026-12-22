/** What the drawing toolbox needs from a map, so it works the same on MapLibre and OpenLayers. */
import type * as maplibregl from "maplibre-gl";

import type { LngLat } from "@/shared/map/draw/geometry";

export type DrawSurface = {
  container: HTMLElement;
  /** Pixels from the container's top left corner; null before the map is drawn. */
  project: (at: LngLat) => [number, number] | null;
  unproject: (x: number, y: number) => LngLat | null;
  /** Called whenever the map moves, zooms or changes size. */
  onView: (cb: () => void) => () => void;
  /** Called with the place clicked (not after a drag). */
  onClick: (cb: (at: LngLat) => void) => () => void;
  /** While a tool is on: crosshair, and no zoom on double-click. */
  setDrawing: (on: boolean) => void;
};

export function maplibreSurface(m: maplibregl.Map): DrawSurface {
  return {
    container: m.getContainer(),
    project: (at) => { const p = m.project(at); return [p.x, p.y]; },
    unproject: (x, y) => { const p = m.unproject([x, y]); return [p.lng, p.lat]; },
    onView: (cb) => { m.on("move", cb); m.on("resize", cb); return () => { m.off("move", cb); m.off("resize", cb); }; },
    onClick: (cb) => {
      const on = (e: maplibregl.MapMouseEvent) => cb([e.lngLat.lng, e.lngLat.lat]);
      m.on("click", on);
      return () => { m.off("click", on); };
    },
    setDrawing: (on) => { m.getCanvas().style.cursor = on ? "crosshair" : ""; },    // double-click zoom is off in ProjectMap
  };
}
