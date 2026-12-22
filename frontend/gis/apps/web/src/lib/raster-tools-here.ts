import { getRasterTool } from "@geolibre/processing";

import { isTauri } from "./is-tauri";

/**
 * GEIDA: whether a raster tool can run where the app is open. Without GeoLibre's local Python service (the web app) only
 * the tools with an in-browser version do, and zonal statistics, which run on the GEIDA server.
 */
export function rasterToolRunsHere(id: string): boolean {
  return id === "zonal" || isTauri() || Boolean(getRasterTool(id)?.supportsClient);
}
