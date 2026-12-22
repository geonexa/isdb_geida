import { ArrowRight, BookOpen, ChevronLeft, CircleCheckBig, Download, Info } from "lucide-react";
import { useEffect } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import "@/features/case-studies/case-studies.css";
import { CASES, type CaseBlock, type CaseStudy } from "@/features/case-studies/content";
import { SHOTS } from "@/features/case-studies/shots";
import { BlockView, rich, useCurrentSection } from "@/features/guide/blocks";
import NotFound from "@/features/site/NotFound";
import { useTitle } from "@/shared/lib/dom";

const Files = ({ study }: { study: CaseStudy }) => (
  <ul className="case-files">
    {study.files.map(([label, href]) => <li key={href}><a className="btn btn-outline" href={href} target="_blank" rel="noopener"><Download aria-hidden="true" />{label}</a></li>)}
  </ul>
);

function CaseBlockView({ b, study }: { b: CaseBlock; study: CaseStudy }) {
  if ("find" in b) return <div className="case-find"><CircleCheckBig aria-hidden="true" /><p>{rich(b.find)}</p></div>;
  if ("pictures" in b) return <div className="case-pictures">{b.pictures.map((x, i) => <CaseBlockView key={i} b={x} study={study} />)}</div>;
  if ("files" in b) return <Files study={study} />;
  return <BlockView b={b} dir={`case-studies/${study.slug}`} shots={SHOTS[study.slug]} />;
}

function CaseList() {
  useTitle("Case studies");
  return (
    <>
      <section className="page-head">
        <div className="wrap">
          <Link className="back-link" to="/"><ChevronLeft aria-hidden="true" />Home</Link>
          <div className="page-title">
            <span className="page-icon"><BookOpen aria-hidden="true" /></span>
            <div>
              <h1>Case studies</h1>
              <p>Explore how GEIDA transforms geospatial data into actionable insights, measurable results and evidence-based reporting.</p>
            </div>
          </div>
        </div>
      </section>
      <section className="guide-home">
        <div className="wrap">
          <ul className="case-cards">
            {CASES.map((c) => (
              <li key={c.slug}>
                <Link to={`/case-studies/${c.slug}`}>
                  <img src={`/img/case-studies/${c.slug}/${c.cover}.webp`} alt="" width={1360} height={800} />
                  <div>
                    <small>{c.sectors}</small>
                    <h2>{c.title}</h2>
                    <p>{c.summary}</p>
                    <span className="case-more">Read the case study<ArrowRight aria-hidden="true" /></span>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </>
  );
}

function CaseStory({ study }: { study: CaseStudy }) {
  useTitle(`${study.short} · Case studies`);
  const { hash, key } = useLocation();
  const navigate = useNavigate();
  const current = useCurrentSection(study.chapters);
  useEffect(() => { if (hash) document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView(); }, [hash, key]);

  return (
    <>
      <section className="page-head case-head">
        <div className="wrap">
          <Link className="back-link" to="/case-studies"><ChevronLeft aria-hidden="true" />Case studies</Link>
          <h1>{study.title}</h1>
          <p className="case-lead">{study.summary}</p>
          <dl className="case-facts">
            <div><dt>Place</dt><dd>{study.place}</dd></div>
            <div><dt>Sectors</dt><dd>{study.sectors}</dd></div>
            <div><dt>Stage</dt><dd>{study.stage}</dd></div>
          </dl>
        </div>
      </section>
      <div className="case wrap">
        <aside className="guide-side">
          <nav aria-label="Steps of the case study">
            <ol>{study.chapters.map((c) => <li key={c.id}><Link to={`#${c.id}`} aria-current={c.id === current ? "true" : undefined}>{c.short}</Link></li>)}</ol>
          </nav>
          <label className="guide-pick"><span>Go to step</span>
            <select className="input" value={current} onChange={(e) => navigate(`#${e.target.value}`)}>
              {study.chapters.map((c, i) => <option key={c.id} value={c.id}>{i + 1}. {c.short}</option>)}
            </select>
          </label>
        </aside>
        <article className="guide-body">
          <ul className="case-figures">{study.figures.map(([v, l]) => <li key={l}><strong>{v}</strong><span>{l}</span></li>)}</ul>
          <div className="alert alert-info guide-note" role="note"><Info aria-hidden="true" /><div>{study.note}</div></div>
          {study.chapters.map((c, i) => (
            <section key={c.id} id={c.id}>
              <h2><span className="case-n">{i + 1}</span>{c.title}</h2>
              {c.blocks.map((b, n) => <CaseBlockView key={n} b={b} study={study} />)}
            </section>
          ))}
        </article>
      </div>
    </>
  );
}

export default function CaseStudiesPage() {
  const { slug } = useParams();
  if (!slug) return <CaseList />;
  const study = CASES.find((c) => c.slug === slug);
  return study ? <CaseStory key={study.slug} study={study} /> : <NotFound />;
}
