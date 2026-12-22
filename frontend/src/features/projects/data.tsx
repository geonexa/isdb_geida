import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Lock, Users } from "lucide-react";
import "@/features/projects/projects.css";

import { api } from "@/shared/api/client";
import type { Meta, Project, ProjectItem, Visibility } from "@/features/projects/types";

export function useMeta() {
  return useQuery({ queryKey: ["projects-meta"], queryFn: () => api<Meta>("/api/projects/meta/"), staleTime: 10 * 60_000 });
}

export function useProject(code?: string) {
  return useQuery({
    queryKey: ["project", code],
    queryFn: () => api<{ project: Project }>(`/api/projects/${code}/`).then((d) => d.project),
    enabled: !!code,
  });
}

/** Store a fresh project (from any API response) in the query cache. */
export function useSetProject() {
  const qc = useQueryClient();
  return (p: Project) => {
    qc.setQueryData(["project", p.code], p);
    qc.invalidateQueries({ queryKey: ["projects"] });
  };
}

export const label = (opts: { value: string; label: string }[] | undefined, v: string) =>
  opts?.find((o) => o.value === v)?.label ?? v;

export const km2 = (n: number) =>
  n >= 100 ? `${Math.round(n).toLocaleString()} km²` : `${n.toLocaleString(undefined, { maximumFractionDigits: 2 })} km²`;

export const STEP_NAMES = ["Identity", "Area", "Themes", "Results", "Documents"] as const;

export const MISSING_LABELS: Record<string, string> = {
  code: "Project code",
  title: "Title",
  country_iso3: "Country",
  sector: "Sector",
  stage: "Cycle stage",
  area: "Area of influence",
};

export function StatusChip({ status, text }: { status: string; text?: string }) {
  return <span className={`pchip pchip-${status}`}>{text ?? { draft: "Draft", review: "Under review", published: "Published" }[status] ?? status}</span>;
}

export const VISIBILITIES: { value: Visibility; label: string; help: string }[] = [
  { value: "shared", label: "Shared with GEIDA users", help: "Anyone signed in to GEIDA can view the project, its analyses and reports. They can't edit it." },
  { value: "private", label: "Private", help: "Only you, reviewers and administrators can view it." },
];

/** "Private" or "Shared" for a published project; before that, what it will be. */
export function VisibilityTag({ project: p, long }: { project: Pick<ProjectItem, "status" | "visibility">; long?: boolean }) {
  const shared = p.visibility === "shared";
  const Icon = shared ? Users : Lock;
  if (p.status !== "published" && !long) return null;
  const text = p.status === "published" ? (shared ? "Shared" : "Private") : shared ? "Shared after publishing" : "Private after publishing";
  return <span className="pvis" title={shared ? "Visible to everyone signed in to GEIDA once published" : "Visible to the owner, reviewers and administrators only"}><Icon aria-hidden="true" />{text}</span>;
}
