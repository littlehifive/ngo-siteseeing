import type { Position } from "./types";

export const POSITION_ORDER: Position[] = ["first_screen", "lower", "one_click", "absent"];

export const POSITION_LABEL: Record<Position | "uncertain", string> = {
  first_screen: "First screen",
  lower: "Further down",
  one_click: "One click away",
  absent: "Not found",
  uncertain: "Uncertain",
};

export const POSITION_SHORT: Record<Position | "uncertain", string> = {
  first_screen: "First screen",
  lower: "Further down",
  one_click: "One click",
  absent: "Not found",
  uncertain: "Uncertain",
};

export function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
}

export function plural(n: number, one: string, many?: string): string {
  return `${n} ${n === 1 ? one : (many ?? `${one}s`)}`;
}

export function pct(n: number, d: number): string {
  if (!d) return "0%";
  return `${Math.round((n / d) * 100)}%`;
}

/** Hue (0-360) of the most saturated, reasonably large swatch; -1 for near-greys. */
export function dominantHue(swatches: { hex: string; share: number }[]): number {
  let best = -1;
  let bestScore = 0;
  for (const s of swatches) {
    const r = parseInt(s.hex.slice(1, 3), 16) / 255;
    const g = parseInt(s.hex.slice(3, 5), 16) / 255;
    const b = parseInt(s.hex.slice(5, 7), 16) / 255;
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const l = (max + min) / 2;
    const d = max - min;
    const sat = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1));
    const score = sat * Math.sqrt(s.share) * (l > 0.08 && l < 0.95 ? 1 : 0.2);
    if (sat < 0.18 || score <= bestScore) continue;
    let h = 0;
    if (max === r) h = ((g - b) / d) % 6;
    else if (max === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    best = (h * 60 + 360) % 360;
    bestScore = score;
  }
  return best;
}
