/** A map position as kept in a page's address: "zoom_lat_lon", e.g. "9.25_2.5312_34.6601". */
export type MapView = { zoom: number; center: [number, number] };

export function parseView(s: string | null | undefined): MapView | null {
  const m = /^(\d+(?:\.\d+)?)_(-?\d+(?:\.\d+)?)_(-?\d+(?:\.\d+)?)$/.exec(s ?? "");
  if (!m) return null;
  const [zoom, lat, lon] = m.slice(1).map(Number);
  return zoom <= 24 && Math.abs(lat) <= 85 && Math.abs(lon) <= 180 ? { zoom, center: [lon, lat] } : null;
}

export const formatView = (zoom: number, lat: number, lon: number) =>
  [zoom.toFixed(2), lat.toFixed(5), lon.toFixed(5)].map(Number).join("_");
