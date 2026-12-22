import { Info, TriangleAlert, X, ZoomIn } from "lucide-react";
import { Fragment, useEffect, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";

import "@/features/guide/guide.css";
import type { Block } from "@/features/guide/content";

/** Text and picture blocks shared by the user guide and the case studies. */
export type Shots = Record<string, { w: number; h: number; marks: number[][] }>;

/** **bold** and [text](/address) in texts. */
export function rich(text: string): ReactNode {
  return text.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/).map((s, i) => {
    if (s.startsWith("**")) return <strong key={i}>{s.slice(2, -2)}</strong>;
    const m = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(s);
    return m ? <Link key={i} className="text-link" to={m[2]}>{m[1]}</Link> : <Fragment key={i}>{s}</Fragment>;
  });
}

/** A picture that opens larger; `dir` is its folder under public/img. */
export function Shot({ name, alt, keys, cap, dir, shots }: { name: string; alt: string; keys?: string[]; cap?: string; dir: string; shots: Shots }) {
  const s = shots[name];
  const dialog = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => { if (open) dialog.current?.showModal(); }, [open]);
  if (!s) return null;
  const picture = (
    <span className="guide-pic" style={{ aspectRatio: `${s.w} / ${s.h}` }}>
      <img src={`/img/${dir}/${name}.webp`} alt={alt} width={s.w} height={s.h} loading="lazy" />
      {keys && s.marks.map(([x, y], i) => <i key={i} aria-hidden="true" style={{ left: `${x}%`, top: `${y}%` }}>{i + 1}</i>)}
    </span>
  );
  return (
    <figure className={`guide-shot${s.w < 700 ? " is-narrow" : ""}`} style={{ ["--w" as string]: `${Math.min(s.w, 460)}px` }}>
      <button type="button" onClick={() => setOpen(true)} aria-label={`Enlarge picture: ${alt}`}>{picture}<span className="guide-zoom" aria-hidden="true"><ZoomIn /></span></button>
      {keys && <ol className="guide-keys">{keys.map((k) => <li key={k}><span>{rich(k)}</span></li>)}</ol>}
      {cap && <figcaption>{rich(cap)}</figcaption>}
      {open && (
        <dialog ref={dialog} className="guide-dialog" aria-label={alt} onClose={() => setOpen(false)} onClick={() => dialog.current?.close()}>
          <button type="button" className="round-btn" aria-label="Close picture"><X aria-hidden="true" /></button>
          <div style={{ width: `min(94vw, ${s.w * 1.2}px, calc(90dvh * ${s.w / s.h}))` }}>{picture}</div>
        </dialog>
      )}
    </figure>
  );
}

export function BlockView({ b, dir, shots }: { b: Block; dir: string; shots: Shots }) {
  if ("p" in b) return <p>{rich(b.p)}</p>;
  if ("steps" in b) return <ol className="guide-steps">{b.steps.map((s) => <li key={s}><span>{rich(s)}</span></li>)}</ol>;
  if ("list" in b) return <ul className="tips guide-list">{b.list.map((s) => <li key={s}>{rich(s)}</li>)}</ul>;
  if ("shot" in b) return <Shot name={b.shot} alt={b.alt} keys={b.keys} cap={b.cap} dir={dir} shots={shots} />;
  if ("note" in b) return <div className="alert alert-info guide-note" role="note"><Info aria-hidden="true" /><div>{rich(b.note)}</div></div>;
  if ("warn" in b) return <div className="alert guide-note guide-warn" role="note"><TriangleAlert aria-hidden="true" /><div>{rich(b.warn)}</div></div>;
  return (
    <table className="guide-table">
      <thead><tr>{b.head.map((h, i) => <th key={i} scope="col">{h}</th>)}</tr></thead>
      <tbody>{b.rows.map((r) => <tr key={r[0]}>{r.map((c, i) => <td key={i} data-head={i ? b.head[i] : undefined}>{rich(c)}</td>)}</tr>)}</tbody>
    </table>
  );
}

/** The section being read, for "On this page". */
export function useCurrentSection(sections: { id: string }[]) {
  const [id, setId] = useState(sections[0].id);
  useEffect(() => {
    setId(sections[0].id);
    const update = () => {
      const end = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
      const passed = sections.filter((s) => (document.getElementById(s.id)?.getBoundingClientRect().top ?? Infinity) < 160);
      setId((end ? sections.at(-1) : passed.at(-1) ?? sections[0])!.id);
    };
    window.addEventListener("scroll", update, { passive: true });
    return () => window.removeEventListener("scroll", update);
  }, [sections]);
  return id;
}
