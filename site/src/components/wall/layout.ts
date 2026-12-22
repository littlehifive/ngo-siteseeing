import { POSITION_LABEL, POSITION_ORDER } from "@/lib/format";
import type { Tile, WallMode } from "@/lib/types";

export const TILE_W = 480; // native thumbnail size
export const TILE_H = 300;
const ASPECT = TILE_W / TILE_H;

export interface Slot {
  x: number;
  y: number;
  w: number;
  h: number;
  alpha: number;
}

export interface GroupLabel {
  key: string;
  text: string;
  count: number;
  x: number;
  y: number;
  w: number;
  accent: boolean;
  orient: "below" | "left";
}

export interface Layout {
  slots: Record<string, Slot>;
  labels: GroupLabel[];
}

export interface CodeInfo {
  label: string;
  type: string;
  /** presence codes only: whether a menu or footer link can make the signal "one click away" */
  oneClick?: boolean;
  options?: { value: string; label: string }[];
}

interface Group {
  key: string;
  label: string;
  ids: string[];
  accent: boolean;
}

function fit(n: number, W: number, H: number, gap: number) {
  // Largest tile (fewest columns) for which n tiles fit in W x H.
  for (let cols = 1; cols <= Math.max(1, n); cols++) {
    const tw = (W - (cols - 1) * gap) / cols;
    const th = tw / ASPECT;
    const rows = Math.ceil(n / cols);
    if (rows * th + (rows - 1) * gap <= H) return { cols, tw, th };
  }
  const cols = Math.max(1, n);
  const tw = (W - (cols - 1) * gap) / cols;
  return { cols, tw, th: tw / ASPECT };
}

function sortTiles(tiles: Tile[], sort: "name" | "screens" | "hue"): Tile[] {
  const t = [...tiles];
  if (sort === "name") t.sort((a, b) => a.name.localeCompare(b.name));
  if (sort === "screens") t.sort((a, b) => a.screens - b.screens);
  if (sort === "hue") t.sort((a, b) => (a.hue < 0 ? 999 : a.hue) - (b.hue < 0 ? 999 : b.hue));
  return t;
}

function alphaFor(tile: Tile, highlight?: { code: string; values: string[] } | null): number {
  if (!highlight) return 1;
  return highlight.values.includes(tile.v[highlight.code] ?? "") ? 1 : -1; // -1 = dimmed
}

function wrappedLines(text: string, width: number): number {
  const per = Math.max(6, Math.floor(width / 7));
  let lines = 1;
  let cur = 0;
  for (const w of text.split(" ")) {
    const add = cur ? w.length + 1 : w.length;
    if (cur && cur + add > per) {
      lines++;
      cur = w.length;
    } else cur += add;
  }
  return lines;
}

/** More groups than this and the columns get too narrow for their labels, and phone bands too short for tiles. */
const MAX_GROUPS = 7;

/** Keep the largest groups and fold the rest into one; each tile's hover card still names its own value. */
function foldSmallGroups(groups: Group[], byHue: Tile[]): Group[] {
  if (groups.length <= MAX_GROUPS) return groups;
  const unc = groups.find((g) => g.key === "uncertain");
  const rest = groups.filter((g) => g.key !== "uncertain");
  // A kept "Other" option would read like the folded group, so it folds too.
  const kept = rest.slice(0, MAX_GROUPS - (unc ? 2 : 1)).filter((g) => g.key !== "other");
  const folded = rest.filter((g) => !kept.includes(g));
  const order = new Map(byHue.map((t, i) => [t.id, i]));
  const ids = folded.flatMap((g) => g.ids).sort((a, b) => (order.get(a) ?? 0) - (order.get(b) ?? 0));
  return [...kept, { key: "_rest", label: "Everything else", ids, accent: false }, ...(unc ? [unc] : [])];
}

export function groupsFor(mode: WallMode, tiles: Tile[], info: Record<string, CodeInfo>): Group[] {
  const byHue = sortTiles(tiles, "hue");
  if (mode.kind === "position") {
    const keys: string[] = POSITION_ORDER.filter((k) => k !== "one_click" || info[mode.code]?.oneClick);
    if (byHue.some((t) => t.v[mode.code] === "uncertain")) keys.push("uncertain");
    return keys.map((k) => ({
      key: k,
      label: POSITION_LABEL[k as keyof typeof POSITION_LABEL],
      ids: byHue.filter((t) => (t.v[mode.code] ?? "uncoded") === k).map((t) => t.id),
      accent: k === "first_screen",
    }));
  }
  if (mode.kind === "category") {
    const opts = info[mode.code]?.options ?? [];
    const groups = opts
      .map((o) => ({ key: o.value, label: o.label, ids: byHue.filter((t) => t.v[mode.code] === o.value).map((t) => t.id), accent: false }))
      .filter((g) => g.ids.length > 0);
    const unc = byHue.filter((t) => t.v[mode.code] === "uncertain").map((t) => t.id);
    if (unc.length) groups.push({ key: "uncertain", label: "Uncertain", ids: unc, accent: false });
    groups.sort((a, b) => (a.key === "uncertain" ? 1 : b.key === "uncertain" ? -1 : b.ids.length - a.ids.length));
    const shown = foldSmallGroups(groups, byHue);
    if (shown[0]) shown[0].accent = true;
    return shown;
  }
  return [];
}

export function computeLayout(
  tiles: Tile[],
  mode: WallMode,
  W: number,
  H: number,
  info: Record<string, CodeInfo>,
  highlight?: { code: string; values: string[] } | null,
): Layout {
  const slots: Record<string, Slot> = {};
  const labels: GroupLabel[] = [];
  const pad = W < 640 ? 14 : 28;
  // A fixed 6px gap would take a fifth of the width once a thousand tiles shrink to ~25px; scale it down.
  const n = tiles.length;
  const gap = n > 700 ? (W < 640 ? 1 : 2) : n > 300 ? (W < 640 ? 2 : 3) : W < 640 ? 4 : 6;
  const byId = new Map(tiles.map((t) => [t.id, t]));

  if (mode.kind === "grid") {
    const ordered = sortTiles(tiles, mode.sort);
    const { cols, tw, th } = fit(ordered.length, W - pad * 2, H - pad * 2, gap);
    const rows = Math.ceil(ordered.length / cols);
    const blockW = cols * tw + (cols - 1) * gap;
    const blockH = rows * th + (rows - 1) * gap;
    const ox = (W - blockW) / 2;
    const oy = (H - blockH) / 2;
    ordered.forEach((t, i) => {
      const c = i % cols;
      const r = Math.floor(i / cols);
      slots[t.id] = { x: ox + c * (tw + gap), y: oy + r * (th + gap), w: tw, h: th, alpha: alphaFor(t, highlight) };
    });
    return { slots, labels };
  }

  const groups = groupsFor(mode, tiles, info);
  const maxN = Math.max(1, ...groups.map((g) => g.ids.length));
  const narrow = W < 640;

  if (!narrow) {
    // Columns side by side; tiles stack upward from a shared baseline (a unit chart).
    const colGap = groups.length > 5 ? 16 : 28;
    const colW = (W - pad * 2 - (groups.length - 1) * colGap) / Math.max(groups.length, 1);
    // Room under the baseline for the count and the longest label as it wraps (13px text, ~7px a character).
    const lines = Math.max(1, ...groups.map((g) => wrappedLines(g.label, colW)));
    const labelH = Math.max(64, 54 + 18 * lines - pad);
    const availH = H - pad * 2 - labelH;
    const { cols: k, tw, th } = fit(maxN, colW, availH, gap);
    const baseline = pad + availH;
    groups.forEach((g, gi) => {
      const colX = pad + gi * (colW + colGap);
      const x0 = colX + (colW - (k * tw + (k - 1) * gap)) / 2;
      g.ids.forEach((id, i) => {
        const c = i % k;
        const r = Math.floor(i / k);
        slots[id] = { x: x0 + c * (tw + gap), y: baseline - (r + 1) * th - r * gap, w: tw, h: th, alpha: alphaFor(byId.get(id)!, highlight) };
      });
      labels.push({ key: g.key, text: g.label, count: g.ids.length, x: colX, y: baseline + 14, w: colW, accent: g.accent, orient: "below" });
    });
  } else {
    // Phones: one band per group, tiles flow left to right after a label column. All tiles share one
    // size, and each band is only as tall as its tiles (or its label) need, so the largest size that
    // fits the whole stack wins.
    const labelW = 88;
    const labelH = 64; // count plus up to three lines of label
    const rowGap = 12;
    const availW = W - pad * 2 - labelW;
    const availH = H - pad * 2 - (groups.length - 1) * rowGap;
    const bandH = (n: number, k: number, th: number) => {
      const rows = Math.ceil(Math.max(n, 1) / k);
      return Math.max(labelH, rows * th + (rows - 1) * gap);
    };
    let best = { k: maxN, tw: 10, th: 10 };
    for (let k = 1; k <= maxN; k++) {
      const tw = (availW - (k - 1) * gap) / k;
      const th = tw / ASPECT;
      const total = groups.reduce((s, g) => s + bandH(g.ids.length, k, th), 0);
      best = { k, tw, th };
      if (total <= availH) break;
    }
    let y0 = pad;
    groups.forEach((g) => {
      g.ids.forEach((id, i) => {
        const c = i % best.k;
        const r = Math.floor(i / best.k);
        slots[id] = { x: pad + labelW + c * (best.tw + gap), y: y0 + r * (best.th + gap), w: best.tw, h: best.th, alpha: alphaFor(byId.get(id)!, highlight) };
      });
      labels.push({ key: g.key, text: g.label, count: g.ids.length, x: pad, y: y0, w: labelW - 8, accent: g.accent, orient: "left" });
      y0 += bandH(g.ids.length, best.k, best.th) + rowGap;
    });
  }

  // Tiles without a value for this code (not yet coded) park off to the side, faded.
  for (const t of tiles) {
    if (!slots[t.id]) slots[t.id] = { x: W + 40, y: H / 2, w: 40, h: 25, alpha: 0 };
  }
  return { slots, labels };
}
