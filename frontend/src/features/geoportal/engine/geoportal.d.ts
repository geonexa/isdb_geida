import type { Geometry } from "geojson";

import type { DrawSurface } from "@/shared/map/draw/surface";

export type Portal = {
  destroy: () => void;
  /** The map, for the drawing toolbox. */
  surface: DrawSurface;
  getArea: () => Geometry | null;
  setArea: (g: Geometry | null) => void;
  /** Hides the area layer while the toolbox shows the shapes. */
  setToolbox: (open: boolean) => void;
};
export function initGeoportal(cfg: {
  catalog: unknown;
  basemaps: unknown;
  areas: { signedIn: boolean; api: string; countries: string };
  /** A drawing button was pressed: a tool, or "edit" for the area there is. */
  onDraw: (tool: string) => void;
  /** The area was opened, uploaded or cleared: drawing ends. */
  onReplaced: () => void;
}): Portal;
