import "ol/ol.css";
import "@/shared/styles/catalog.css";
import "@/features/geoportal/geoportal.css";
import "@/shared/styles/basemap.css";

import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { useLocation } from "react-router-dom";

import { api } from "@/shared/api/client";
import { useAuth } from "@/features/auth/AuthContext";
import { initGeoportal, type Portal as Engine } from "@/features/geoportal/engine/geoportal.js";
import { Markup } from "@/features/geoportal/Markup";
import type { GeoportalConfig } from "@/features/geoportal/types";
import { useToast } from "@/shared/components/Toasts";
import { useBodyClass, useTitle } from "@/shared/lib/dom";
import { DrawToolbox } from "@/shared/map/draw/DrawToolbox";
import { fromGeometry, toMultiPolygon, type DrawTool, type Shape } from "@/shared/map/draw/geometry";
import { useDraw, type DrawTask } from "@/shared/map/draw/useDraw";

function Portal({ cfg, signedIn }: { cfg: GeoportalConfig; signedIn: boolean }) {
  const { pathname } = useLocation();
  const toast = useToast();
  const [engine, setEngine] = useState<Engine | null>(null);
  // The project area being drawn with the drawing toolbox (none: the toolbox is closed). `n` makes every opening a new task.
  const [area, setArea] = useState<{ n: number; start?: DrawTool; shapes: Shape[] } | null>(null);
  useEffect(() => {
    const portal = initGeoportal({
      catalog: cfg.catalog,
      basemaps: cfg.basemaps,
      areas: { signedIn, api: "/api/geoportal/areas/", countries: "/data/isdb_member_countries.geojson" },
      onDraw: (tool) => {
        const now = portal.getArea(), shapes = fromGeometry(now);
        // An area with holes or very many points can't be edited by hand; a tool then starts a new one.
        if (tool === "edit" && !shapes) { toast("This area has too many points, or holes, to edit by hand.", "error"); return; }
        setArea((a) => ({ n: (a?.n ?? 0) + 1, start: tool === "edit" ? undefined : (tool as DrawTool), shapes: a?.shapes ?? shapes ?? [] }));
      },
      onReplaced: () => setArea(null),
    });
    setEngine(portal);
    return () => { portal.destroy(); setEngine(null); setArea(null); };
  }, [cfg, signedIn]); // eslint-disable-line react-hooks/exhaustive-deps
  const open = !!area;
  useEffect(() => engine?.setToolbox(open), [engine, open]);
  const task = useMemo<DrawTask | null>(() => area && {
    id: `area-${area.n}`, title: "Project area", tools: ["polygon", "rectangle", "circle"], multi: true, start: area.start, shapes: area.shapes,
    onChange: (shapes) => { setArea((a) => a && { ...a, shapes }); engine?.setArea(toMultiPolygon(shapes)); },
    onDone: () => setArea(null),
  }, [area, engine]);
  const draw = useDraw(task);
  return (
    <>
      <Markup cfg={cfg} signedIn={signedIn} signInHref={`/accounts/sign-in?next=${encodeURIComponent(pathname)}`} />
      {engine && createPortal(<DrawToolbox surface={engine.surface} d={draw} />, engine.surface.container.parentElement!)}
    </>
  );
}

export default function GeoPortalPage() {
  useTitle("Data Catalog");
  useBodyClass("page-map");
  const { user, loading } = useAuth();
  const cfg = useQuery({ queryKey: ["gp-config"], queryFn: () => api<GeoportalConfig>("/api/geoportal/config/"), staleTime: Infinity });
  if (cfg.isError) return <p className="wrap section">Couldn't load the Data Catalog: {(cfg.error as Error).message}</p>;
  if (!cfg.data || loading) return null;
  // Remount when the user signs in or out, so the saved-area tools match.
  return <Portal key={user ? `u${user.id}` : "anon"} cfg={cfg.data} signedIn={!!user} />;
}
