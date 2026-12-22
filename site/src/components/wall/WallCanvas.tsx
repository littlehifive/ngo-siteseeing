"use client";

// The wall: every homepage as a tile on one WebGL canvas (PixiJS), moved between arrangements with
// GSAP. Motion (the React library) is deliberately not used anywhere in this tree.

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Application, Container, Graphics } from "pixi.js";
import gsap from "gsap";
import { asset } from "@/lib/asset";
import { POSITION_SHORT } from "@/lib/format";
import type { Atlas, Tile, WallMode } from "@/lib/types";
import { computeLayout, TILE_H, TILE_W, type CodeInfo, type GroupLabel, type Slot } from "./layout";

interface Props {
  tiles: Tile[];
  /** one image holding every thumbnail; without it each thumbnail loads on its own */
  atlas?: Atlas | null;
  mode: WallMode;
  info: Record<string, CodeInfo>;
  highlight?: { code: string; values: string[] } | null;
  /** code whose value is shown in the hover card */
  focusCode?: string | null;
}

interface TileObj {
  c: Container;
  ph: Graphics;
}

export default function WallCanvas({ tiles, atlas, mode, info, highlight, focusCode }: Props) {
  const hostRef = useRef<HTMLDivElement>(null);
  const appRef = useRef<Application | null>(null);
  const objsRef = useRef<Map<string, TileObj>>(new Map());
  const hoverRef = useRef<Graphics | null>(null);
  const slotsRef = useRef<Record<string, Slot>>({});
  const firstLayout = useRef(true);
  const [ready, setReady] = useState(false);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [labels, setLabels] = useState<GroupLabel[]>([]);
  const [hovered, setHovered] = useState<string | null>(null);
  const router = useRouter();
  const tileById = useMemo(() => new Map(tiles.map((t) => [t.id, t])), [tiles]);
  const reduce = useRef(false);

  // ---- init Pixi once
  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    reduce.current = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let cancelled = false;
    let app: Application | null = null;

    (async () => {
      const PIXI = await import("pixi.js");
      app = new PIXI.Application();
      await app.init({
        resizeTo: host,
        backgroundAlpha: 0,
        antialias: true,
        autoDensity: true,
        resolution: Math.min(window.devicePixelRatio || 1, 2),
      });
      if (cancelled) {
        app.destroy(true, { children: true });
        return;
      }
      app.canvas.style.position = "absolute";
      app.canvas.style.inset = "0";
      host.appendChild(app.canvas);
      appRef.current = app;

      const layer = new PIXI.Container();
      app.stage.addChild(layer);
      const hover = new PIXI.Graphics();
      app.stage.addChild(hover);
      hoverRef.current = hover;

      for (const t of tiles) {
        const c = new PIXI.Container();
        c.eventMode = "static";
        c.cursor = "pointer";
        c.hitArea = new PIXI.Rectangle(0, 0, TILE_W, TILE_H);
        const ph = new PIXI.Graphics().rect(0, 0, TILE_W, TILE_H).fill(t.color);
        c.addChild(ph);
        c.alpha = 0;
        c.on("pointerover", () => setHovered(t.id));
        c.on("pointerout", () => setHovered((h) => (h === t.id ? null : h)));
        c.on("pointertap", () => router.push(`/site/${t.id}/`));
        layer.addChild(c);
        objsRef.current.set(t.id, { c, ph });
      }
      setReady(true);

      const addSprite = (id: string, tex: import("pixi.js").Texture) => {
        const o = objsRef.current.get(id);
        if (!o) return;
        const s = new PIXI.Sprite(tex);
        s.width = TILE_W;
        s.height = TILE_H;
        s.alpha = 0;
        o.c.addChild(s);
        gsap.to(s, { alpha: 1, duration: reduce.current ? 0 : 0.5, delay: reduce.current ? 0 : Math.random() * 0.6 });
      };

      // One atlas texture for every tile when the export wrote one.
      if (atlas) {
        try {
          const sheet = await PIXI.Assets.load(asset(atlas.src));
          if (cancelled) return;
          for (const t of tiles) {
            const i = atlas.index[t.id];
            if (i === undefined) continue;
            const frame = new PIXI.Rectangle((i % atlas.cols) * atlas.w, Math.floor(i / atlas.cols) * atlas.h, atlas.w, atlas.h);
            addSprite(t.id, new PIXI.Texture({ source: sheet.source, frame }));
          }
          return;
        } catch {
          /* fall back to single thumbnails */
        }
      }

      // Load thumbnails progressively; tiles show their dominant colour until then.
      const queue = [...tiles];
      const worker = async () => {
        while (queue.length && !cancelled) {
          const t = queue.shift()!;
          try {
            const tex = await PIXI.Assets.load(asset(t.thumb));
            if (cancelled) return;
            addSprite(t.id, tex);
          } catch {
            /* keep the colour placeholder */
          }
        }
      };
      await Promise.all(Array.from({ length: 6 }, worker));
    })();

    const ro = new ResizeObserver((entries) => {
      const r = entries[0].contentRect;
      setSize({ w: Math.round(r.width), h: Math.round(r.height) });
    });
    ro.observe(host);

    return () => {
      cancelled = true;
      ro.disconnect();
      objsRef.current.forEach((o) => gsap.killTweensOf([o.c, o.c.scale]));
      objsRef.current.clear();
      if (appRef.current) {
        appRef.current.destroy(true, { children: true });
        appRef.current = null;
      }
    };
    // tiles are static for the life of the page
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ---- apply layout whenever mode, highlight or size changes
  useEffect(() => {
    if (!ready || size.w === 0 || size.h === 0) return;
    const layout = computeLayout(tiles, mode, size.w, size.h, info, highlight);
    slotsRef.current = layout.slots;
    setLabels(layout.labels);
    const dim = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--tile-dim")) || 0.18;
    const ids = Object.keys(layout.slots);
    const n = ids.length;
    const instant = reduce.current;
    const intro = firstLayout.current;
    firstLayout.current = false;

    ids.forEach((id, i) => {
      const o = objsRef.current.get(id);
      if (!o) return;
      const s = layout.slots[id];
      const scale = s.w / TILE_W;
      const alpha = s.alpha === -1 ? dim : s.alpha;
      gsap.killTweensOf([o.c, o.c.scale]);
      if (instant) {
        o.c.position.set(s.x, s.y);
        o.c.scale.set(scale);
        o.c.alpha = alpha;
        return;
      }
      if (intro) {
        // Assemble from a loose scatter into the first arrangement.
        o.c.position.set(s.x + (Math.random() - 0.5) * size.w * 0.5, s.y + size.h * (0.3 + Math.random() * 0.4));
        o.c.scale.set(scale * 0.6);
      }
      const delay = (i / Math.max(n, 1)) * (intro ? 0.9 : 0.45);
      const ease = "expo.inOut";
      const duration = intro ? 1.4 : 1.05;
      gsap.to(o.c, { x: s.x, y: s.y, alpha, duration, delay, ease });
      gsap.to(o.c.scale, { x: scale, y: scale, duration, delay, ease });
    });
  }, [ready, size, mode, highlight, tiles, info]);

  // ---- hover outline
  useEffect(() => {
    const g = hoverRef.current;
    if (!g) return;
    g.clear();
    if (!hovered) return;
    const s = slotsRef.current[hovered];
    if (!s) return;
    const accent = getComputedStyle(document.documentElement).getPropertyValue("--accent-fill").trim() || "#c4ea3b";
    g.rect(s.x - 2, s.y - 2, s.w + 4, s.h + 4).stroke({ width: 2, color: accent });
  }, [hovered, labels]);

  const hoverTile = hovered ? tileById.get(hovered) : null;
  const hoverSlot = hovered ? slotsRef.current[hovered] : null;
  const focusLabel = (() => {
    if (!hoverTile || !focusCode) return null;
    const v = hoverTile.v[focusCode];
    if (!v) return null;
    const ci = info[focusCode];
    if (ci?.type === "presence") return `${ci.label}: ${POSITION_SHORT[v as keyof typeof POSITION_SHORT] ?? v}`;
    const opt = ci?.options?.find((o) => o.value === v);
    return `${ci?.label ?? focusCode}: ${opt?.label ?? v}`;
  })();

  const labelTotal = labels.reduce((t, l) => t + l.count, 0);
  const share = (n: number) => {
    const v = (100 * n) / Math.max(1, labelTotal);
    return n > 0 && v < 1 ? "<1%" : `${Math.round(v)}%`;
  };

  return (
    <div ref={hostRef} className="absolute inset-0 overflow-hidden" aria-hidden="false">
      {/* Group labels, positioned in canvas space: share of the wall */}
      {labels.map((l) => (
        <div
          key={`${l.key}-${l.orient}`}
          className="swap-enter pointer-events-none absolute"
          style={{ left: l.x, top: l.y, width: l.w }}
        >
          {l.orient === "below" ? (
            <div className="border-t border-line pt-2">
              <div className={`font-mono text-2xl leading-none tnum ${l.accent ? "text-accent" : "text-ink"}`}>
                {share(l.count)}
              </div>
              <div className="mt-1 text-[13px] leading-snug text-muted">{l.text}</div>
            </div>
          ) : (
            <div>
              <div className={`font-mono text-lg leading-none tnum ${l.accent ? "text-accent" : "text-ink"}`}>
                {share(l.count)}
              </div>
              <div className="mt-1 text-[11px] leading-tight text-muted">{l.text}</div>
            </div>
          )}
        </div>
      ))}

      {/* Hover card */}
      {hoverTile && hoverSlot && (
        <div
          className="pointer-events-none absolute z-10 w-[280px] border border-line bg-bg/95 p-3 shadow-[0_12px_40px_-12px_rgb(0_0_0/0.45)] backdrop-blur"
          style={{
            left: Math.min(Math.max(hoverSlot.x, 8), Math.max(size.w - 288, 8)),
            top: hoverSlot.y > 150 ? hoverSlot.y - 10 : hoverSlot.y + hoverSlot.h + 10,
            transform: hoverSlot.y > 150 ? "translateY(-100%)" : undefined,
          }}
        >
          <div className="text-sm font-semibold leading-tight text-ink">{hoverTile.name}</div>
          <div className="mt-0.5 font-mono text-[11px] text-faint">{hoverTile.domain}</div>
          {hoverTile.headline && <div className="mt-2 text-[13px] leading-snug text-muted">&ldquo;{hoverTile.headline}&rdquo;</div>}
          {focusLabel && <div className="mt-2 border-t border-line pt-2 text-[12px] text-ink">{focusLabel}</div>}
        </div>
      )}
    </div>
  );
}
