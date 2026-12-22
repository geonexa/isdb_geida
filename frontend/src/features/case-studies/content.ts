import { KARABAKH_CANAL } from "@/features/case-studies/karabakh-canal";
import { MOROTO } from "@/features/case-studies/moroto";
import type { Block } from "@/features/guide/content";

/**
 * Case studies (/case-studies): stories of how a project team uses GEIDA, for readers who are not mapping experts.
 * To add one: write its file like moroto.ts, put its pictures in public/img/case-studies/<slug>/ and add it to CASES.
 */
export type CaseBlock =
  | Block
  | { find: string }          // what the team learned
  | { pictures: Block[] }     // two pictures per row
  | { files: true };          // the study's downloads
export type Chapter = { id: string; title: string; short: string; blocks: CaseBlock[] };
export type CaseStudy = {
  slug: string; title: string; short: string; summary: string; place: string; sectors: string; stage: string;
  cover: string; coverAlt: string; figures: [string, string][]; note: string; files: [string, string][]; chapters: Chapter[];
};

export const CASES: CaseStudy[] = [MOROTO, KARABAKH_CANAL];
