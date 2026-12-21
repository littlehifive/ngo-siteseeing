// Server-only: reads the exported JSON at build time.
import fs from "node:fs";
import path from "node:path";
import { dominantHue } from "./format";
import type { Codebook, Scorecard, Site, Summary, Tile } from "./types";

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
