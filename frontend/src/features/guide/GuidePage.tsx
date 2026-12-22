import {
  ChevronLeft, ChevronRight, CircleCheckBig, Compass, FileText, FlaskConical, FolderPlus, Info, LifeBuoy, Map as MapIcon,
  Rocket, ScanSearch, Search, Wrench, type LucideIcon,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import "@/features/guide/guide.css";
import { BlockView, useCurrentSection } from "@/features/guide/blocks";
import { TOPICS, UPDATED, type Block, type Topic } from "@/features/guide/content";
import { SHOTS } from "@/features/guide/shots";
import NotFound from "@/features/site/NotFound";
import { useTitle } from "@/shared/lib/dom";

const ICONS: Record<string, LucideIcon> = {
  rocket: Rocket, "folder-plus": FolderPlus, map: MapIcon, flask: FlaskConical, compass: Compass, wrench: Wrench, scan: ScanSearch,
  file: FileText, check: CircleCheckBig, help: LifeBuoy,
};
const TopicIcon = ({ name }: { name: string }) => { const I = ICONS[name] ?? Info; return <I aria-hidden="true" />; };

const plain = (text: string) => text.replace(/\*\*/g, "").replace(/\[([^\]]+)\]\([^)]+\)/g, "$1");

function blockTexts(b: Block): string[] {
  if ("p" in b) return [b.p];
  if ("steps" in b) return b.steps;
  if ("list" in b) return b.list;
  if ("shot" in b) return b.keys ?? [];
  if ("note" in b) return [b.note];
  if ("warn" in b) return [b.warn];
  return b.rows.map((r) => r.join(": "));
}
// Every sentence of the guide with where it is, for the search.
const INDEX = TOPICS.flatMap((t) => t.sections.map((s) => ({
  topic: t, section: s, title: `${t.title} ${s.title}`.toLowerCase(), texts: s.blocks.flatMap(blockTexts).map(plain),
})));

function search(q: string) {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return INDEX.map((e) => {
    const all = `${e.title} ${e.texts.join(" ")}`.toLowerCase();
    if (!words.every((w) => all.includes(w))) return null;
    const hits = (s: string) => words.filter((w) => s.toLowerCase().includes(w)).length;
    const best = e.texts.reduce((a, b) => (hits(b) > hits(a) ? b : a), e.texts[0] ?? "");
    return { ...e, best, score: hits(e.title) * 10 + hits(best) };
  }).filter((x) => x != null).sort((a, b) => b.score - a.score).slice(0, 12);
}

function SearchBox({ compact }: { compact?: boolean }) {
  const [q, setQ] = useState("");
  const found = useMemo(() => search(q), [q]);
  const { pathname, hash } = useLocation();
  useEffect(() => setQ(""), [pathname, hash]);
  const navigate = useNavigate();
  const to = (r: (typeof found)[number]) => `/guide/${r.topic.slug}#${r.section.id}`;
  return (
    <div className={`guide-search${compact ? " is-compact" : ""}`}>
      <form role="search" onSubmit={(e) => { e.preventDefault(); if (found[0]) navigate(to(found[0])); }}>
        <Search aria-hidden="true" />
        <input type="search" className="input" value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Escape") setQ(""); }}
          placeholder={compact ? "Search the guide" : "What do you need help with?"} aria-label="Search the guide" />
      </form>
      {q.trim() && (
        <div className="guide-found">
          <p className="visually-hidden" role="status">{found.length} results</p>
          {found.length === 0 ? <p className="muted">Nothing found for “{q.trim()}”. Try another word, such as area, report or share.</p> : (
            <ul>{found.map((r) => (
              <li key={`${r.topic.slug}-${r.section.id}`}>
                <Link to={to(r)} onClick={() => setQ("")}><small>{r.topic.title}</small><strong>{r.section.title}</strong><span>{r.best}</span></Link>
              </li>
            ))}</ul>
          )}
        </div>
      )}
    </div>
  );
}

function GuideHome() {
  useTitle("User guide");
  return (
    <>
      <section className="page-head guide-head">
        <div className="wrap">
          <Link className="back-link" to="/"><ChevronLeft aria-hidden="true" />Home</Link>
          <div className="page-title">
            <span className="page-icon"><LifeBuoy aria-hidden="true" /></span>
            <div>
              <h1>User guide</h1>
              <p>Explore GEIDA's tools, features and workflows through practical, step-by-step guidance.</p>
            </div>
          </div>
          <SearchBox />
        </div>
      </section>
      <section className="guide-home">
        <div className="wrap">
          <p className="guide-new">New to GEIDA? Begin with <Link className="text-link" to="/guide/getting-started">Getting started</Link>, then <Link className="text-link" to="/guide/create-a-project">Create a project</Link>.</p>
          <ul className="guide-cards">
            {TOPICS.map((t) => (
              <li key={t.slug}>
                <Link to={`/guide/${t.slug}`}>
                  <TopicIcon name={t.icon} />
                  <h2>{t.title}</h2>
                  <p>{t.summary}</p>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </>
  );
}

function GuideTopic({ topic }: { topic: Topic }) {
  useTitle(`${topic.title} · User guide`);
  const { hash, key } = useLocation();
  const navigate = useNavigate();
  const current = useCurrentSection(topic.sections);
  const i = TOPICS.indexOf(topic);
  const prev = TOPICS[i - 1], next = TOPICS[i + 1];
  // A link to a section, also when this page has just been loaded.
  useEffect(() => { if (hash) document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView(); }, [hash, key, topic]);

  return (
    <div className="guide wrap">
      <aside className="guide-side">
        <Link className="back-link" to="/guide"><ChevronLeft aria-hidden="true" />User guide</Link>
        <SearchBox compact />
        <nav aria-label="Guide topics">
          <ul>{TOPICS.map((t) => (
            <li key={t.slug}><Link to={`/guide/${t.slug}`} aria-current={t === topic ? "page" : undefined}><TopicIcon name={t.icon} />{t.title}</Link></li>
          ))}</ul>
        </nav>
        <label className="guide-pick"><span>Topic</span>
          <select className="input" value={topic.slug} onChange={(e) => navigate(`/guide/${e.target.value}`)}>
            {TOPICS.map((t) => <option key={t.slug} value={t.slug}>{t.title}</option>)}
          </select>
        </label>
      </aside>

      <article className="guide-body">
        <header>
          <h1>{topic.title}</h1>
          <p className="guide-lead">{topic.summary}</p>
        </header>
        <details className="guide-toc-small">
          <summary>On this page</summary>
          <ul>{topic.sections.map((s) => <li key={s.id}><Link to={`#${s.id}`}>{s.title}</Link></li>)}</ul>
        </details>
        {topic.sections.map((s) => (
          <section key={s.id} id={s.id}>
            <h2>{s.title}</h2>
            {s.blocks.map((b, n) => <BlockView key={n} b={b} dir="guide" shots={SHOTS} />)}
          </section>
        ))}
        <p className="guide-updated muted">Last updated {UPDATED}</p>
        <nav className="guide-nav" aria-label="Previous and next topic">
          {prev && <Link to={`/guide/${prev.slug}`}><ChevronLeft aria-hidden="true" /><span><small>Previous</small>{prev.title}</span></Link>}
          {next && <Link className="is-next" to={`/guide/${next.slug}`}><span><small>Next</small>{next.title}</span><ChevronRight aria-hidden="true" /></Link>}
        </nav>
      </article>

      <nav className="guide-toc" aria-label="On this page">
        <h2>On this page</h2>
        <ul>{topic.sections.map((s) => <li key={s.id}><Link to={`#${s.id}`} aria-current={s.id === current ? "true" : undefined}>{s.title}</Link></li>)}</ul>
      </nav>
    </div>
  );
}

export default function GuidePage() {
  const { topic } = useParams();
  if (!topic) return <GuideHome />;
  const t = TOPICS.find((x) => x.slug === topic);
  return t ? <GuideTopic key={t.slug} topic={t} /> : <NotFound />;
}
