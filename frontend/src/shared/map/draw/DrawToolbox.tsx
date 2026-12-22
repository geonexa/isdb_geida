import "@/shared/map/draw/draw.css";

import { Check, Circle, MapPin, Pentagon, Redo2, Spline, Square, Trash2, Undo2 } from "lucide-react";
import { useEffect, useReducer, useRef, useState } from "react";
import type React from "react";

import { handles, insertPoint, isArea, isComplete, measure, midpoints, moveHandle, outline, removePoint, roundLngLat, type DrawTool, type LngLat, type Shape } from "@/shared/map/draw/geometry";
import type { DrawSurface } from "@/shared/map/draw/surface";
import type { Draw } from "@/shared/map/draw/useDraw";

const TOOLS: Record<DrawTool, { label: string; icon: typeof MapPin }> = {
  pin: { label: "Pin", icon: MapPin },
  line: { label: "Line", icon: Spline },
  polygon: { label: "Polygon", icon: Pentagon },
  rectangle: { label: "Rectangle", icon: Square },
  circle: { label: "Circle", icon: Circle },
};
/** How close a click must be to a point to count as on it (pixels). */
const NEAR = 9;

function hint(tool: DrawTool | null, shapes: Shape[], multi?: boolean) {
  const open = shapes.find((s) => s.open), n = open?.coords.length ?? 0;
  if (!tool) {
    const s = shapes[0];
    if (!s) return "Choose a tool to draw";
    return s.tool === "pin" ? "Drag it to move it" : `Drag points to adjust${multi ? "; pick a tool to add a shape" : ""}`;
  }
  if (tool === "pin") return shapes.some(isComplete) && !multi ? "Click again or drag to move it" : "Click the map to place it";
  if (tool === "rectangle") return n ? "Click the opposite corner" : "Click the first corner";
  if (tool === "circle") return n ? "Click to set the size" : "Click the centre";
  if (!n) return shapes.some(isComplete) && !multi ? "Click the map to draw a new one instead" : "Click the map to start";
  if (n < (tool === "line" ? 2 : 3)) return "Click the next point";
  return tool === "line" ? "Click to add points; double-click to finish" : "Click to add corners; double-click to finish";
}

/**
 * The drawing toolbox: what is drawn, on top of the map, and the tools at its top centre. Put it in a positioned
 * box that covers the map. It shows only while there is a task (see useDraw).
 */
export function DrawToolbox({ surface, d }: { surface: DrawSurface | null; d: Draw }) {
  if (!surface || !d.task) return null;
  return <div className="draw-wrap"><DrawOverlay surface={surface} d={d} /><DrawBar d={d} /></div>;
}

function DrawBar({ d }: { d: Draw }) {
  const task = d.task!, { tool, undo, redo, finish, cancel, remove } = d;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest?.("input, textarea, select, [contenteditable], [role=dialog]")) return;
      const z = (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z";
      if (z) { if (e.shiftKey) redo(); else undo(); }
      else if (e.key === "Escape" && tool) cancel();
      else if (e.key === "Enter" && tool && !(e.target as HTMLElement).closest?.("button, a")) finish();
      else if ((e.key === "Delete" || e.key === "Backspace") && !e.ctrlKey && !e.metaKey) remove();
      else return;
      e.preventDefault();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [tool, undo, redo, finish, cancel, remove]);
  const open = task.shapes.find((s) => s.open);
  const ready = open ? isComplete(open) : task.shapes.some(isComplete);
  const size = measure(task.shapes);
  return (
    <div className="draw-bar" role="toolbar" aria-label="Drawing tools">
      <span className="draw-what"><strong>{task.title}</strong><small aria-live="polite">{size && <b>{size}</b>}{hint(tool, task.shapes, task.multi)}</small></span>
      <span className="draw-btns">
        {task.tools.map((t) => {
          const { label, icon: Icon } = TOOLS[t];
          return <button key={t} type="button" className="draw-tool" aria-pressed={tool === t} aria-label={label} title={label} onClick={() => d.pick(tool === t ? null : t)}><Icon aria-hidden="true" /></button>;
        })}
      </span>
      <span className="draw-btns">
        <button type="button" onClick={undo} disabled={!d.canUndo} aria-label="Undo" title="Undo (Ctrl+Z)"><Undo2 aria-hidden="true" /></button>
        <button type="button" onClick={redo} disabled={!d.canRedo} aria-label="Redo" title="Redo (Ctrl+Shift+Z)"><Redo2 aria-hidden="true" /></button>
        <button type="button" onClick={remove} disabled={!task.shapes.length} aria-label="Delete" title={task.shapes.length > 1 ? "Delete the selected shape" : "Delete"}><Trash2 aria-hidden="true" /></button>
        {tool ? <button type="button" className="draw-main" onClick={finish} disabled={!ready}><Check aria-hidden="true" />{task.onDone ? "Finish shape" : "Done"}</button>
          : task.onDone && <button type="button" className="draw-main" onClick={task.onDone}><Check aria-hidden="true" />Done</button>}
      </span>
    </div>
  );
}

/** `off`: where on the point it was grabbed, in pixels, so it doesn't jump to the pointer. */
type Drag = { shape: number; handle: number; from: Shape; now: Shape; moved: boolean; off: [number, number] };

/** The shapes, drawn over the map as SVG so handles can be dragged the same way on every map. */
function DrawOverlay({ surface, d }: { surface: DrawSurface; d: Draw }) {
  const [, redraw] = useReducer((n: number) => n + 1, 0);
  const [pointer, setPointer] = useState<LngLat | null>(null);
  const [drag, setDrag] = useState<Drag | null>(null);
  const finishedAt = useRef(0);
  const { task, tool, click } = d;
  const shapes = task!.shapes, opened = shapes.some((s) => s.open);

  useEffect(() => surface.onView(redraw), [surface]);
  useEffect(() => { surface.setDrawing(!!tool); return () => surface.setDrawing(false); }, [surface, tool]);
  useEffect(() => surface.onClick((at) => {
    const a = surface.project(at);
    click(at, (p) => { const b = surface.project(p); return !!a && !!b && Math.hypot(a[0] - b[0], a[1] - b[1]) <= NEAR; });
  }), [surface, click]);
  // The second click of a double-click finishes a shape; the double-click itself must not then remove a point.
  const was = useRef(opened);
  useEffect(() => { if (was.current && !opened) finishedAt.current = Date.now(); was.current = opened; }, [opened]);
  // The next side or the size follows the pointer while a shape is open.
  useEffect(() => {
    if (!opened) { setPointer(null); return; }
    const move = (e: PointerEvent) => { const r = surface.container.getBoundingClientRect(); setPointer(surface.unproject(e.clientX - r.left, e.clientY - r.top)); };
    surface.container.addEventListener("pointermove", move);
    return () => surface.container.removeEventListener("pointermove", move);
  }, [surface, opened]);

  const at = (e: { clientX: number; clientY: number }, off: [number, number]): LngLat | null => {
    const r = surface.container.getBoundingClientRect(), p = surface.unproject(e.clientX - r.left - off[0], e.clientY - r.top - off[1]);
    return p && roundLngLat(p);
  };
  const start = (e: React.PointerEvent, shape: number, handle: number, from: Shape) => {
    if (e.button) return;
    e.preventDefault(); e.stopPropagation();
    const r = surface.container.getBoundingClientRect(), p = surface.project(handles(from)[handle]);
    setDrag({ shape, handle, from, now: from, moved: false, off: p ? [e.clientX - r.left - p[0], e.clientY - r.top - p[1]] : [0, 0] });
  };
  // Followed on the window: the pointer may leave the point, and the point pulled out of a side is a new element.
  const dragging = useRef(drag);
  dragging.current = drag;
  useEffect(() => {
    if (!drag) return;
    const move = (e: PointerEvent) => { const g = dragging.current, p = g && at(e, g.off); if (p && g) setDrag({ ...g, now: moveHandle(g.from, g.handle, p), moved: true }); };
    const up = () => { const g = dragging.current; if (g?.moved) d.edit(g.shape, g.now); setDrag(null); };
    const stop = () => setDrag(null);
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", stop);
    return () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up); window.removeEventListener("pointercancel", stop); };
  }, [!!drag, surface, d.edit]); // eslint-disable-line react-hooks/exhaustive-deps
  const px = (c: LngLat[]) => c.map((p) => surface.project(p)).filter((p): p is [number, number] => !!p);
  const path = (c: LngLat[], close: boolean) => { const p = px(c); return p.length ? `M${p.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join("L")}${close ? "Z" : ""}` : ""; };

  return (
    <svg className="draw-svg" aria-hidden="true">
      {shapes.map((saved, i) => {
        const s = drag?.shape === i ? drag.now : saved;
        const live: Shape = s.open && pointer ? { ...s, coords: s.tool === "line" || s.tool === "polygon" ? [...s.coords, pointer] : [s.coords[0], pointer] } : s;
        const line = outline(live), area = isArea(s.tool) && line.length >= 3;
        const on = s.open || (!tool && i === d.selected);
        return (
          <g key={i} className={on ? "is-on" : undefined}>
            {s.tool !== "pin" && line.length > 1 && <>
              <path className="draw-halo" d={path(line, area)} />
              <path className={`draw-shape${area ? " is-area" : ""}`} d={path(line, area)} />
            </>}
            {on && !s.open && (drag ? [] : midpoints(s)).map((m) => {
              const [p] = px([m.at]);
              return p && <circle key={`m${m.after}`} className="draw-mid" cx={p[0]} cy={p[1]} r={5}
                onPointerDown={(e) => { const next = insertPoint(s, m.after, roundLngLat(m.at)); start(e, i, m.after + 1, next); }} />;
            })}
            {(on || s.tool === "pin") && handles(s).map((h, k) => {
              const [p] = px([h]);
              if (!p) return null;
              // While drawing, clicks on the points go to the map: they finish the shape.
              const grabbable = !s.open && (!tool || s.tool === "pin");
              const events = grabbable ? { onPointerDown: (e: React.PointerEvent) => start(e, i, k, s) } : { style: { pointerEvents: "none" as const } };
              return s.tool === "pin"
                ? <g key={k} className="draw-pin" transform={`translate(${p[0]} ${p[1]})`} {...events}><path d="M0 0C-3-7-10-11-10-19a10 10 0 0 1 20 0C10-11 3-7 0 0Z" /><circle cy={-19} r={3.6} /></g>
                : <circle key={k} className="draw-pt" cx={p[0]} cy={p[1]} r={6} {...events}
                    onDoubleClick={() => { const less = Date.now() - finishedAt.current > 600 ? removePoint(s, k) : null; if (less) d.edit(i, less); }}>{grabbable && removePoint(s, k) && <title>Drag to move, double-click to remove</title>}</circle>;
            })}
          </g>
        );
      })}
    </svg>
  );
}
