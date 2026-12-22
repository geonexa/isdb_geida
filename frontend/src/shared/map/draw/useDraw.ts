import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { contains, isComplete, roundLngLat, type DrawTool, type LngLat, type Shape } from "@/shared/map/draw/geometry";

/** Something the user is asked to draw. Whoever asks keeps the shapes; the toolbox shows while there is a task. */
export type DrawTask = {
  id: string; title: string;
  /** The tools offered, the first one switched on at the start. */
  tools: DrawTool[];
  /** Several shapes (areas); otherwise a new shape replaces the one there. */
  multi?: boolean;
  /** Tool to start with, instead of the first. */
  start?: DrawTool;
  shapes: Shape[]; onChange: (shapes: Shape[]) => void;
  /** Shows a Done button that ends drawing. */
  onDone?: () => void;
};

const same = (a: Shape[], b: Shape[]) => JSON.stringify(a) === JSON.stringify(b);
const isOpen = (s: Shape) => !!s.open;

/** State of the drawing toolbox for a task: the tool in use, the selected shape and the undo history. */
export function useDraw(task: DrawTask | null) {
  const [tool, setTool] = useState<DrawTool | null>(null);
  const [selected, setSelected] = useState(0);
  const [past, setPast] = useState<Shape[][]>([]);
  const [future, setFuture] = useState<Shape[][]>([]);
  const live = useRef({ task, tool });
  live.current = { task, tool: live.current.tool };
  const key = task ? `${task.id}|${task.tools.join()}|${task.start ?? ""}` : "";
  // The shapes as of the last click. Whoever keeps them may answer a render or two later, and the next click must not
  // start from the older ones: answers to anything but the latest change are passed over.
  const now = useRef<Shape[]>([]), seen = useRef<Shape[] | null>(null), sent = useRef<Shape[][]>([]), forKey = useRef(key);
  if (forKey.current !== key) { forKey.current = key; sent.current = []; seen.current = null; }
  const given = task?.shapes ?? null;
  if (given !== seen.current || !given) {
    seen.current = given;
    const k = given ? sent.current.findIndex((x) => same(x, given)) : -1;
    if (k >= 0 && k < sent.current.length - 1) sent.current = sent.current.slice(k + 1);
    else { sent.current = []; now.current = given ?? []; }
  }
  const send = useCallback((next: Shape[]) => {
    sent.current = [...sent.current, next];
    now.current = next;
    live.current.task?.onChange(next);
  }, []);
  const switchTool = useCallback((next: DrawTool | null) => { live.current.tool = next; setTool(next); }, []);
  // A new task starts with an empty history, drawing unless its shape is there already (a pin can always be moved).
  useEffect(() => {
    const t = live.current.task;
    const first = t?.start ?? t?.tools[0] ?? null;
    switchTool(t && (first === "pin" || t.start || !t.shapes.some(isComplete)) ? first : null);
    setSelected(0); setPast([]); setFuture([]);
  }, [key]);

  const change = useCallback((next: Shape[]) => {
    const t = live.current.task;
    if (!t || same(now.current, next)) return;
    const before = now.current;
    setPast((p) => [...p, before]);
    setFuture([]);
    send(next);
  }, []);
  /** Close the shape being drawn; one with too few points goes. */
  const settle = useCallback((shapes: Shape[]) => shapes.filter((s) => !s.open || isComplete(s)).map(({ open: _, ...s }) => s), []);

  const finish = useCallback(() => {
    const t = live.current.task;
    if (!t) return;
    const next = settle(now.current);
    change(next);
    setSelected(Math.max(0, next.length - 1));
    switchTool(null);
  }, [change, settle]);
  const pick = useCallback((next: DrawTool | null) => {
    const t = live.current.task;
    if (t) change(settle(now.current));
    switchTool(next);
  }, [change, settle]);

  /** A click on the map. `near` says whether a place is under the pointer (to close a shape on its own points). */
  const click = useCallback((at: LngLat, near: (p: LngLat) => boolean) => {
    const { task: t, tool: on } = live.current;
    if (!t) return;
    const p = roundLngLat(at);
    if (!on) {
      const hit = now.current.findIndex((s) => contains(s, p));
      if (hit >= 0) setSelected(hit);
      return;
    }
    const base = t.multi ? now.current : [];
    if (on === "pin") {
      change([...base, { tool: "pin", coords: [p] }]);
      setSelected(base.length);
      return;
    }
    const i = now.current.findIndex(isOpen), s = now.current[i];
    if (!s) {
      change([...base, { tool: on, coords: [p], open: true }]);
      setSelected(base.length);
      return;
    }
    const put = (next: Shape) => now.current.map((x, k) => (k === i ? next : x));
    if (near(s.coords[s.coords.length - 1]) || (on === "polygon" && near(s.coords[0]))) {
      // On its last point (a double-click) or the first corner: the shape is finished.
      if (isComplete(s)) finish();
      return;
    }
    if (on === "rectangle" || on === "circle") {
      change(put({ tool: on, coords: [s.coords[0], p] }));
      switchTool(null);
      return;
    }
    change(put({ ...s, coords: [...s.coords, p] }));
  }, [change, finish]);

  /** After undo or redo: carry on drawing the shape that is open again. */
  const follow = (shapes: Shape[]) => {
    const o = shapes.find(isOpen);
    if (o) switchTool(o.tool);
    setSelected((s) => Math.max(0, Math.min(s, shapes.length - 1)));
  };
  const undo = useCallback(() => {
    const t = live.current.task;
    if (!t || !past.length) return;
    const prev = past[past.length - 1];
    setPast(past.slice(0, -1)); setFuture([now.current, ...future]);
    send(prev); follow(prev);
  }, [past, future]);
  const redo = useCallback(() => {
    const t = live.current.task;
    if (!t || !future.length) return;
    const next = future[0];
    setFuture(future.slice(1)); setPast([...past, now.current]);
    const wasOpen = now.current.some(isOpen);
    send(next); follow(next);
    if (wasOpen && !next.some(isOpen)) switchTool(null);
  }, [past, future]);

  /** Delete the shape being drawn, else the selected one. */
  const remove = useCallback(() => {
    const t = live.current.task;
    if (!t) return;
    const i = now.current.findIndex(isOpen);
    const gone = i >= 0 ? i : Math.min(selected, now.current.length - 1);
    const next = now.current.filter((_, k) => k !== gone);
    change(next);
    setSelected(Math.max(0, next.length - 1));
    if (!next.length) switchTool(live.current.tool ?? t.tools[0]);
  }, [change, selected]);
  /** Escape: drop the shape being drawn, or stop drawing. */
  const cancel = useCallback(() => {
    const t = live.current.task;
    if (!t) return;
    if (now.current.some(isOpen)) change(now.current.filter((s) => !s.open));
    else if (now.current.length) switchTool(null);
  }, [change]);
  const edit = useCallback((i: number, s: Shape) => {
    const t = live.current.task;
    if (t) change(now.current.map((x, k) => (k === i ? s : x)));
  }, [change]);

  return useMemo(() => ({
    task, tool, pick, selected, click, finish, undo, redo, remove, cancel, edit, canUndo: past.length > 0, canRedo: future.length > 0,
  }), [task, tool, pick, selected, click, finish, undo, redo, remove, cancel, edit, past.length, future.length]);
}
export type Draw = ReturnType<typeof useDraw>;
