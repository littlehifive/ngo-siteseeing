// Server-only: reads the exported JSON at build time.
import fs from "node:fs";
import path from "node:path";
import { dominantHue } from "./format";
import type { Atlas, CatalogItem, Codebook, Facet, Scorecard, Site, Summary, Tile } from "./types";

const DIR = path.join(process.cwd(), "public", "data");

function read<T>(name: string, fallback: T): T {
  const p = path.join(DIR, name);
  if (!fs.existsSync(p)) return fallback;
  return JSON.parse(fs.readFileSync(p, "utf8")) as T;
}

export function getSites(): Site[] {
  return read<Site[]>("sites.json", []);
}

export function getSite(id: string): Site | undefined {
  return getSites().find((s) => s.id === id);
}

export function getCodebook(): Codebook {
  return read<Codebook>("codebook.json", { version: "0", first_screen_px: 900, dimensions: {}, codes: [] });
}

export function getSummary(): Summary {
  return read<Summary>("summary.json", { n_sites: 0, n_coded: 0, codes: {} });
}

export function getAtlas(): Atlas | null {
  return read<Atlas | null>("atlas.json", null);
}

export function getScorecard(): Scorecard | null {
  return read<Scorecard | null>("scorecard.json", null);
}

export function toTiles(sites: Site[], codebook: Codebook): Tile[] {
  return sites.map((s) => {
    const v: Record<string, string> = {};
    for (const c of codebook.codes) {
      const r = s.codes[c.id];
      if (!r) continue;
      if (r.status === "uncertain" || r.status === "pending") {
        v[c.id] = "uncertain";
      } else if (c.type === "presence") {
        v[c.id] = r.position ?? "absent";
      } else if (c.type === "category" && r.value) {
        v[c.id] = r.value;
      }
    }
    const colors = s.computed.colors_first_screen ?? [];
    return {
      id: s.id,
      name: s.name,
      domain: s.domain,
      thumb: s.shots.thumb,
      color: colors[0]?.hex ?? "#777777",
      headline: s.codes.headline?.value ?? null,
      v,
      screens: s.computed.screens,
      hue: dominantHue(colors),
    };
  });
}

export function toCatalog(sites: Site[], codebook: Codebook): CatalogItem[] {
  const tiles = new Map(toTiles(sites, codebook).map((t) => [t.id, t]));
  return sites.map((s) => {
    const t = tiles.get(s.id)!;
    const d = s.design;
    return {
      id: s.id,
      name: s.name,
      domain: s.domain,
      thumb: s.shots.thumb,
      colors: (s.computed.colors_first_screen ?? []).slice(0, 5).map((c) => c.hex),
      hue: t.hue,
      screens: s.computed.screens,
      headline: t.headline,
      v: t.v,
      d: d
        ? {
            theme: d.theme,
            headings: d.type.heading_style === "unknown" ? undefined : d.type.heading_style,
            buttons: d.buttons.shape ?? undefined,
          }
        : {},
    };
  });
}

const FACET_CODES = ["hero_subject", "hero_media", "lead_frame", "primary_cta"];

export function catalogFacets(codebook: Codebook): Facet[] {
  const out: Facet[] = [];
  for (const id of FACET_CODES) {
    const c = codebook.codes.find((x) => x.id === id);
    if (!c?.options) continue;
    out.push({ key: id, label: c.label, source: "code", options: c.options.map((o) => ({ value: o.value, label: o.label })) });
  }
  out.push(
    { key: "theme", label: "Theme", source: "design", options: [{ value: "light", label: "Light" }, { value: "dark", label: "Dark" }] },
    {
      key: "headings",
      label: "Heading type",
      source: "design",
      options: [
        { value: "sans", label: "Sans serif" },
        { value: "serif", label: "Serif" },
        { value: "display", label: "Display" },
      ],
    },
    {
      key: "buttons",
      label: "Button shape",
      source: "design",
      options: [
        { value: "square", label: "Square" },
        { value: "rounded", label: "Rounded" },
        { value: "pill", label: "Pill" },
      ],
    },
  );
  return out;
}

/** Presence codes offered as "on the first screen" toggles in the catalog. */
export const FIRST_SCREEN_TOGGLES = [
  "donate_ask",
  "claim_reach",
  "mission_statement",
  "people_pictured",
  "children_pictured",
  "ev_story",
  "partner_logos",
  "ask_newsletter",
];
