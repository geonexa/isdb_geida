import { useQueryClient } from "@tanstack/react-query";
import { ChevronLeft, Download, FileSpreadsheet, FileUp, Info } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";

import { api, ApiError, upload } from "@/shared/api/client";
import { useAuth } from "@/features/auth/AuthContext";
import { FormAlert } from "@/shared/components/Field";
import { useTitle } from "@/shared/lib/dom";
import { label, useMeta } from "@/features/projects/data";
import type { ImportRow } from "@/features/projects/types";

type Preview = { token: string; kind: string; file: string; rows: ImportRow[]; unused_boundaries: string[] };
type Result = { created: number; updated: number; results: { row: number; code: string; status: string; area?: string | null; errors?: string[] }[] };

export default function ImportPage() {
  useTitle("Import projects");
  const { user, loading } = useAuth();
  const meta = useMeta();
  const qc = useQueryClient();
  const [kind, setKind] = useState<"template" | "form">("template");
  const [file, setFile] = useState<File | null>(null);
  const [zip, setZip] = useState<File | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [keep, setKeep] = useState<Record<number, boolean>>({});
  const [apply, setApply] = useState<Record<number, boolean>>({});
  const [result, setResult] = useState<Result | null>(null);
  const [alert, setAlert] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!loading && !user) return <Navigate to="/accounts/sign-in?next=/projects/import" replace />;

  async function onPreview(e: FormEvent) {
    e.preventDefault();
    if (!file) { setAlert("Choose the Excel file."); return; }
    setBusy(true); setAlert(null); setResult(null);
    const form = new FormData();
    form.append("kind", kind);
    form.append("file", file);
    if (zip) form.append("boundaries", zip);
    try {
      const res = await upload<Preview>("/api/projects/import/preview/", form);
      setPreview(res);
      setKeep(Object.fromEntries(res.rows.map((r) => [r.row, r.action !== "error"])));
      setApply(Object.fromEntries(res.rows.map((r) => [r.row, !!r.suggestion && r.boundary !== "file"])));
    } catch (err) {
      setPreview(null);
      setAlert(err instanceof ApiError ? err.message : "Couldn't read the file.");
    } finally { setBusy(false); }
  }

  async function onCommit() {
    if (!preview) return;
    setBusy(true); setAlert(null);
    const rows = preview.rows.filter((r) => keep[r.row]).map((r) => ({ row: r.row, apply_suggestion: !!apply[r.row] }));
    try {
      const res = await api<Result>("/api/projects/import/commit/", { method: "POST", body: { token: preview.token, rows } });
      setResult(res);
      setPreview(null);
      qc.invalidateQueries({ queryKey: ["projects"] });
    } catch (err) {
      setAlert(err instanceof ApiError ? err.message : "Import failed.");
    } finally { setBusy(false); }
  }

  const n = preview ? preview.rows.filter((r) => keep[r.row]).length : 0;

  return (
    <div className="section pimport"><div className="wrap">
      <Link className="back-link" to="/projects"><ChevronLeft aria-hidden="true" />Projects</Link>
      <h1>Import projects</h1>
      <p className="muted">Load several projects at once. Every row is checked first; nothing is saved until you confirm. Imported projects start as drafts.</p>

      <details className="import-guide">
        <summary><Info aria-hidden="true" />How to import projects</summary>
        <div className="import-guide-body">
          <ol>
            <li><strong>Choose the source.</strong> <em>GEIDA template</em>: download it below and fill one project per row.
              <em> Submission form export</em>: the Excel file Microsoft Forms gives for the Project Data Submission Form, as it is.</li>
            <li><strong>Give each project a location</strong> (optional; it can also be set later in the project's Area step):
              <ul>
                <li><strong>Coordinates in the Excel file</strong>: <code>Latitude</code> and <code>Longitude</code> in decimal degrees,
                  e.g. 2.5345 and 34.6543. For several sites, separate with <code>;</code> in the same order (2.53;2.61 and 34.65;34.70).
                  The area becomes a circle around each site (<code>Area radius (km)</code>, 5 km if empty), and the sites are kept as
                  the project's location points for analyses, the Toolbox and Analytics. In the submission form, coordinates written in
                  the answers (e.g. 2.5345, 34.6543 or 2.53° N, 34.65° E) are found too.</li>
                <li><strong>Or boundary files</strong>: a <code>.zip</code> with one file per project, named by project code:
                  <code>UGA1072.geojson</code>, <code>AZE1028.kml</code>, <code>MLI1045.kmz</code>, <code>TCD1052.gpkg</code>, or a zipped
                  shapefile <code>UGA1080.zip</code>. Text after an underscore is ignored (<code>UGA1072_scheme.kml</code>). Several
                  shapes in one file are merged. Up to 50 MB per file. A boundary file wins over coordinates.</li>
              </ul></li>
            <li><strong>Check file.</strong> Every row is checked; nothing is saved yet. Each row shows <em>New</em>, <em>Update</em>
              (same project code: the project is updated, not duplicated) or <em>Error</em>, and its area: the boundary file found, or
              the circle from coordinates (untick it to skip). Boundary files that match no project code are listed.</li>
            <li><strong>Import.</strong> Keep the rows you want and import. Projects start as drafts; open each one to review it and submit.</li>
          </ol>
        </div>
      </details>

      <form className="import-form" onSubmit={onPreview}>
        <div className="mtabs" role="tablist">
          <button type="button" role="tab" aria-selected={kind === "template"} onClick={() => { setKind("template"); setPreview(null); }}><FileSpreadsheet aria-hidden="true" />GEIDA template</button>
          <button type="button" role="tab" aria-selected={kind === "form"} onClick={() => { setKind("form"); setPreview(null); }}><FileUp aria-hidden="true" />Submission form export</button>
        </div>
        <p className="muted small">
          {kind === "template"
            ? <>Fill in the template, one project per row. <a className="text-link" href="/api/projects/import/template/"><Download className="inline-icon" aria-hidden="true" />Download the template</a></>
            : "The Excel export of the Project Data Submission Form (Microsoft Forms). Submitters, links and coordinates are carried over."}
        </p>
        <div className="field-row">
          <label className="dropzone">
            <FileSpreadsheet aria-hidden="true" />
            <span>{file ? file.name : "Excel file (.xlsx)"}</span>
            <input type="file" accept=".xlsx" onChange={(e) => { setFile(e.target.files?.[0] ?? null); setPreview(null); }} />
          </label>
          <label className="dropzone">
            <FileUp aria-hidden="true" />
            <span>{zip ? zip.name : "Boundaries (.zip, optional): one file per project named by code, e.g. AZE1028.kml. Not needed for rows with coordinates"}</span>
            <input type="file" accept=".zip" onChange={(e) => { setZip(e.target.files?.[0] ?? null); setPreview(null); }} />
          </label>
        </div>
        <FormAlert text={alert} />
        <button className="btn btn-dark" disabled={busy || !file}>{busy && !preview ? "Checking…" : "Check file"}</button>
      </form>

      {preview && (
        <section className="import-preview">
          <h2>{preview.rows.length} row{preview.rows.length === 1 ? "" : "s"} in {preview.file}</h2>
          {preview.unused_boundaries.length > 0 && <p className="alert alert-warn">Boundary files with no matching project code: {preview.unused_boundaries.join(", ")}.</p>}
          <div className="ptable-wrap">
            <table className="ptable import-table">
              <thead><tr><th>Import</th><th>Row</th><th>Code</th><th>Title</th><th>Country</th><th>Sector / stage</th><th>Action</th><th>Area</th><th>Notes</th></tr></thead>
              <tbody>
                {preview.rows.map((r) => (
                  <tr key={r.row} className={r.action === "error" ? "is-error" : ""}>
                    <td><input type="checkbox" checked={!!keep[r.row]} disabled={r.action === "error"} onChange={(e) => setKeep((k) => ({ ...k, [r.row]: e.target.checked }))} aria-label={`Import row ${r.row}`} /></td>
                    <td>{r.row}</td>
                    <td className="pcode">{r.code}</td>
                    <td>{r.title}{r.source_info?.submitted_by && <span className="psub">From {r.source_info.submitted_by}</span>}</td>
                    <td>{r.country || <span className="muted">?</span>}</td>
                    <td>{label(meta.data?.sectors, r.sector) || "—"} · {r.stage || "—"}</td>
                    <td><span className={`pchip pchip-${r.action}`}>{{ new: "New", update: "Update", error: "Error" }[r.action]}</span></td>
                    <td>
                      {r.boundary === "file" ? <>File: {r.boundary_file}</>
                        : r.suggestion ? <label className="ind-check"><input type="checkbox" checked={!!apply[r.row]} onChange={(e) => setApply((a) => ({ ...a, [r.row]: e.target.checked }))} />{r.suggestion.label}</label>
                        : r.boundary === "link" ? <span className="muted">Link only</span> : <span className="muted">None</span>}
                    </td>
                    <td className="notes">
                      {r.errors.map((x) => <span key={x} className="psub err">{x}</span>)}
                      {r.warnings.map((x) => <span key={x} className="psub warn">{x}</span>)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="import-actions">
            <button className="btn btn-dark" onClick={onCommit} disabled={busy || n === 0}>{busy ? "Importing…" : `Import ${n} project${n === 1 ? "" : "s"}`}</button>
            <button className="btn btn-outline" onClick={() => setPreview(null)}>Cancel</button>
          </div>
        </section>
      )}

      {result && (
        <section className="import-preview">
          <h2>Imported: {result.created} new, {result.updated} updated</h2>
          <ul className="plain-list">
            {result.results.map((r) => (
              <li key={r.row}>
                <Link className="text-link" to={`/projects/${r.code}`}>{r.code}</Link> — {r.status}{r.area ? `; ${r.area}` : "; no area yet"}
                {r.errors?.map((e) => <span key={e} className="psub err">{e}</span>)}
              </li>
            ))}
          </ul>
          <Link className="btn btn-dark" to="/projects?tab=mine">See my projects</Link>
        </section>
      )}
    </div></div>
  );
}
