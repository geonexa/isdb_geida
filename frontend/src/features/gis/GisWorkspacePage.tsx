import { lazy, Suspense, useLayoutEffect } from "react";

import { useTitle } from "@/shared/lib/dom";

// GeoLibre (gis/apps/web) is part of this app; its code loads on the first visit to Analytics.
const GisApp = lazy(() => import("virtual:gis-mount").then((m) => ({ default: m.GisApp })));

/**
 * Analytics: the GIS workspace (GeoLibre, under gis/) below the GEIDA navbar.
 * Its own menu bar (Project, Edit, View, Add Data, Processing...) is the second navbar.
 */
export default function GisWorkspacePage() {
  useTitle("Analytics");
  // GeoLibre's styles (Tailwind) apply only while <html> has .gis-active; see
  // scripts/postcss-scope-gis.mjs. Undo what the workspace sets on <html> when leaving.
  useLayoutEffect(() => {
    const html = document.documentElement;
    const before = { lang: html.lang, dir: html.dir };
    html.classList.add("gis-active");
    return () => {
      html.classList.remove("gis-active", "dark");
      html.style.colorScheme = "";
      html.lang = before.lang;
      html.dir = before.dir;
    };
  }, []);

  const loadingView = (
    <div className="gis-loading" role="status">
      <span className="tb-spin" aria-hidden="true" />
      Loading the GIS workspace…
    </div>
  );
  return (
    <div className="gis-shell">
      <div className="gis-root">
        <Suspense fallback={loadingView}>
          <GisApp fallback={loadingView} />
        </Suspense>
      </div>
    </div>
  );
}
