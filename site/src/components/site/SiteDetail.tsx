"use client";

// One homepage: the full-page screenshot on the left, every code on the right. Hovering or focusing a
// code outlines its evidence on the screenshot and scrolls it into view.

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ArrowSquareOut } from "@phosphor-icons/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { asset } from "@/lib/asset";
import { issueUrl } from "@/lib/config";
import { POSITION_LABEL, formatDate } from "@/lib/format";
import type { CodeDef, CodeResult, Position, Site } from "@/lib/types";
import DesignPanel from "./DesignPanel";

interface Props {
  site: Site;
  codes: CodeDef[];
  dimensions: Record<string, string>;
  firstScreenPx: number;
  prompt: string | null;
}

const CSS_W = 1440; // evidence boxes are in desktop CSS px

export default function SiteDetail({ site, codes, dimensions, firstScreenPx, prompt }: Props) {
  const [active, setActive] = useState<string | null>(null);
  const viewerRef = useRef<HTMLDivElement>(null);
  const [vw, setVw] = useState(0);
  const reduce = useReducedMotion();

  useEffect(() => {
    const el = viewerRef.current;
    if (!el) return;
    const ro = new ResizeObserver((e) => setVw(e[0].contentRect.width));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const scale = vw / CSS_W;
  const activeRes = active ? site.codes[active] : null;
  const boxes = (activeRes?.evidence ?? []).filter((e) => e.box);

  useEffect(() => {
    const el = viewerRef.current;
    if (!el || !boxes.length || !scale) return;
    const top = Math.min(...boxes.map((b) => b.box!.y)) * scale;
    const inView = top > el.scrollTop + 40 && top < el.scrollTop + el.clientHeight - 80;
    if (!inView) el.scrollTo({ top: Math.max(top - el.clientHeight * 0.3, 0), behavior: reduce ? "auto" : "smooth" });
    // only when the active code changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, scale]);

  const grouped = useMemo(() => {
    const out: { dim: string; items: CodeDef[] }[] = [];
    for (const c of codes) {
      let g = out.find((x) => x.dim === c.dimension);
      if (!g) out.push((g = { dim: c.dimension, items: [] }));
      g.items.push(c);
    }
    return out;
  }, [codes]);

  const headline = site.codes.headline?.value;
  const shotH = site.shot_height * scale;

  return (
    <div className="mx-auto grid max-w-[1400px] gap-0 md:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
      {/* Screenshot viewer */}
      <div className="border-line md:sticky md:top-0 md:h-[100dvh] md:border-r">
        <div ref={viewerRef} className="relative h-[70dvh] overflow-y-auto overscroll-contain md:h-full" tabIndex={0} aria-label={`Full homepage of ${site.name}`}>
          <div className="relative" style={{ height: shotH || undefined }}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={asset(site.shots.full)} alt={`Full homepage of ${site.name}, captured ${formatDate(site.captured_at)}`} className="block w-full" />
            {scale > 0 && (
              <div className="pointer-events-none absolute inset-x-0" style={{ top: firstScreenPx * scale }}>
                <div className="border-t-2 border-dashed border-accent-fill" />
                <span className="absolute right-2 top-1.5 bg-accent-fill px-1.5 py-0.5 font-mono text-[11px] text-accent-ink">first screen ends</span>
              </div>
            )}
            <AnimatePresence>
              {scale > 0 &&
                boxes.map((e, i) => {
                  const b = e.box!;
                  const seg = e.kind === "segment";
                  return (
                    <motion.div
                      key={`${active}-${i}`}
                      initial={reduce ? false : { opacity: 0, scale: 1.04 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.25 }}
                      className={`pointer-events-none absolute ${seg ? "border-l-4 border-accent-fill bg-accent-fill/10" : "outline outline-2 outline-accent-fill bg-accent-fill/20"}`}
                      style={{ left: b.x * scale - (seg ? 0 : 3), top: b.y * scale - 3, width: seg ? 10 : b.w * scale + 6, height: b.h * scale + 6 }}
                    />
                  );
                })}
            </AnimatePresence>
          </div>
        </div>
      </div>

      {/* Codes */}
      <div className="px-5 py-10 md:px-10 md:py-14">
        <div className="max-w-[60ch]">
          <h1 className="text-4xl font-semibold leading-[1.05] tracking-tighter md:text-5xl">{site.name}</h1>
          <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[14px] text-muted">
            <a href={site.url} className="inline-flex items-center gap-1.5 text-ink underline decoration-line underline-offset-4 hover:decoration-ink" rel="noopener">
              {site.domain}
              <ArrowSquareOut size={14} />
            </a>
            <span>Captured {formatDate(site.captured_at)}</span>
          </p>
          {headline && <p className="mt-6 text-xl leading-snug text-ink">&ldquo;{headline}&rdquo;</p>}
        </div>

        <Measures site={site} />

        {site.design && prompt && (
          <DesignPanel
            design={site.design}
            prompt={prompt}
            onBand={(y) => viewerRef.current?.scrollTo({ top: Math.max(0, y * scale - 8), behavior: reduce ? "auto" : "smooth" })}
          />
        )}

        {!site.coded && <p className="mt-10 text-muted">This homepage has not been coded yet.</p>}

        {site.coded && (
          <div className="mt-12 space-y-12">
            {grouped.map((g) => (
              <section key={g.dim}>
                <h2 className="border-b border-line pb-2 text-[13px] font-medium text-faint">{dimensions[g.dim] ?? g.dim}</h2>
                <ul className="mt-1">
                  {g.items.map((c) =>
                    c.id === "headline" ? null : (
                      <CodeRow key={c.id} def={c} res={site.codes[c.id]} active={active === c.id} onActive={setActive} />
                    ),
                  )}
                </ul>
              </section>
            ))}
          </div>
        )}

        <div className="mt-14 border-t border-line pt-6 text-[14px] text-muted">
          <p>Two AI models labelled this page independently. Two AI referees settled disagreements, and a disputed label stands only if both referees chose it.</p>
          <p className="mt-2">
            <a
              className="text-ink underline decoration-line underline-offset-4 hover:decoration-ink"
              href={issueUrl(`Correction: ${site.name}`, `Site: ${site.url}\nCaptured: ${site.captured_at}\n\nWhat is wrong:\n`)}
            >
              Request a correction or removal
            </a>
          </p>
        </div>
      </div>
    </div>
  );
}

function Measures({ site }: { site: Site }) {
  const c = site.computed;
  const items = [
    { k: "Length in screens", v: c.screens },
    { k: "Words", v: c.words },
    { k: "Words on first screen", v: c.words_first_screen },
    { k: "Images", v: c.images },
    { k: "Menu links", v: c.menu_links },
  ];
  return (
    <div className="mt-10">
      <div className="flex h-3 w-full max-w-[420px]" aria-label="Dominant colours of the first screen">
        {c.colors_first_screen.map((s, i) => (
          <span key={i} style={{ background: s.hex, flexGrow: s.share }} title={s.hex} />
        ))}
      </div>
      <dl className="mt-5 grid max-w-[560px] grid-cols-3 gap-x-6 gap-y-4 sm:grid-cols-5">
        {items.map((it) => (
          <div key={it.k}>
            <dt className="text-[12px] leading-tight text-faint">{it.k}</dt>
            <dd className="mt-1 font-mono text-lg text-ink tnum">{it.v}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function PositionChip({ pos }: { pos: Position | "uncertain" }) {
  const cls: Record<string, string> = {
    first_screen: "bg-accent-fill text-accent-ink",
    lower: "border border-accent text-accent",
    one_click: "border border-dashed border-ink/40 text-ink",
    absent: "text-faint",
    uncertain: "border border-dashed border-faint text-faint",
  };
  return <span className={`inline-block whitespace-nowrap px-1.5 py-0.5 font-mono text-[11px] ${cls[pos]}`}>{POSITION_LABEL[pos]}</span>;
}

function CodeRow({ def, res, active, onActive }: { def: CodeDef; res?: CodeResult; active: boolean; onActive: (id: string | null) => void }) {
  if (!res) return null;
  const uncertain = res.status === "uncertain" || res.status === "pending";
  const ev = res.evidence[0];
  let right: React.ReactNode = null;
  if (def.type === "presence") right = <PositionChip pos={uncertain ? "uncertain" : (res.position ?? "absent")} />;
  else if (def.type === "category") {
    const opt = def.options?.find((o) => o.value === res.value);
    right = uncertain ? <PositionChip pos="uncertain" /> : <span className="text-[13px] font-medium text-ink">{opt?.label ?? res.value}</span>;
  }
  const hasBoxes = res.evidence.some((e) => e.box);
  return (
    <li>
      <button
        type="button"
        className={`grid w-full grid-cols-[minmax(0,1fr)_auto] gap-x-4 border-b border-line py-3 text-left transition-colors ${active ? "bg-surface" : "hover:bg-surface/60"} ${hasBoxes ? "" : "cursor-default"}`}
        onMouseEnter={() => onActive(def.id)}
        onMouseLeave={() => onActive(null)}
        onFocus={() => onActive(def.id)}
        onBlur={() => onActive(null)}
        aria-describedby={`q-${def.id}`}
      >
        <span className="px-1">
          <span className="text-[15px] text-ink">{def.label}</span>
          <span id={`q-${def.id}`} className="sr-only">
            {def.question}
          </span>
          {res.value && def.type === "presence" && <span className="mt-1 block text-[13px] text-muted">{res.value}</span>}
          {!uncertain && ev && (ev.quote || ev.note) && (def.type !== "presence" || res.present) && (
            <span className="mt-1 block text-[13px] leading-snug text-muted">
              {ev.quote ? <>&ldquo;{ev.quote.length > 140 ? `${ev.quote.slice(0, 140)}...` : ev.quote}&rdquo;</> : ev.note}
            </span>
          )}
          {uncertain && res.reason && <span className="mt-1 block text-[13px] text-faint">{res.reason}</span>}
          {res.status === "refereed" && <span className="mt-1 block text-[12px] text-faint">The coders disagreed. Both referees chose this answer.</span>}
        </span>
        <span className="self-start pr-1 pt-0.5">{right}</span>
      </button>
    </li>
  );
}
