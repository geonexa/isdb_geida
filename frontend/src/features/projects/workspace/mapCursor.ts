import * as maplibregl from "maplibre-gl";
import { useCallback, useEffect, useRef } from "react";

import type { LngLat } from "@/shared/map/draw/geometry";

/** Shows a place on the map (with a short label) while a chart is hovered; null hides it. */
export type ShowPlace = (at: LngLat | null, label?: string) => void;

/** A marker moved directly on the map, so following the mouse doesn't redraw the page. */
export function useMapCursor(map: maplibregl.Map | null): ShowPlace {
  const marker = useRef<maplibregl.Marker | null>(null);
  useEffect(() => () => { marker.current?.remove(); marker.current = null; }, [map]);
  return useCallback((at, label = "") => {
    if (!at || !map) { marker.current?.remove(); marker.current = null; return; }
    if (!marker.current) {
      const el = document.createElement("div");
      el.className = "map-cursor";
      el.appendChild(document.createElement("span"));
      marker.current = new maplibregl.Marker({ element: el }).setLngLat(at).addTo(map);
    }
    marker.current.setLngLat(at);
    marker.current.getElement().firstElementChild!.textContent = label;
  }, [map]);
}
