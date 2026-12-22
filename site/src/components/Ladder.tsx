"use client";

// Where each signal sits: one row per presence code, segments ordered by prominence.
// Clicking a row points the wall at that signal.

import { motion, useReducedMotion } from "motion/react";
import { ArrowUpRight } from "@phosphor-icons/react";
import { POSITION_LABEL } from "@/lib/format";
import { showOnWall } from "@/lib/wallStore";

export interface LadderRow {
  id: string;
  label: string;
  dimension: string;
  counts: { first_screen: number; lower: number; one_click: number; absent: number; uncertain: number };
}

const SEGMENTS = [
  { key: "first_screen", cls: "bg-accent-fill" },
  { key: "lower", cls: "bg-accent-fill/45" },
  { key: "one_click", cls: "bg-[repeating-linear-gradient(135deg,var(--accent-fill)_0_2px,transparent_2px_6px)]" },
  { key: "absent", cls: "bg-line" },
  { key: "uncertain", cls: "bg-[repeating-linear-gradient(90deg,var(--faint)_0_1px,transparent_1px_4px)]" },
] as const;

const pct = (v: number, n: number) => {
  const p = (100 * v) / Math.max(1, n);
  return v > 0 && p < 0.5 ? "<1%" : `${Math.round(p)}%`;
};

export default function Ladder({ rows, n, dimensions }: { rows: LadderRow[]; n: number; dimensions: Record<string, string> }) {
  const reduce = useReducedMotion();
  const anyUncertain = rows.some((r) => r.counts.uncertain > 0);
  return (
    <div>
      <div className="mb-6 flex flex-wrap gap-x-6 gap-y-2 text-[13px] text-muted">
        {SEGMENTS.filter((s) => s.key !== "uncertain" || anyUncertain).map((s) => (
          <span key={s.key} className="inline-flex items-center gap-2">
            <span className={`inline-block h-3 w-5 ${s.cls}`} aria-hidden />
            {POSITION_LABEL[s.key]}
          </span>
        ))}
      </div>
      <ol className="space-y-1">
        {rows.map((r, i) => {
          const onPage = r.counts.first_screen + r.counts.lower;
          return (
            <li key={r.id}>
              <button
                type="button"
                onClick={() => showOnWall({ kind: "position", code: r.id })}
                className="group grid w-full grid-cols-[minmax(0,1fr)] items-center gap-x-4 gap-y-1.5 py-2 text-left md:grid-cols-[220px_minmax(0,1fr)_88px]"
                aria-label={`${r.label}: ${pct(r.counts.first_screen, n)} on the first screen, ${pct(r.counts.lower, n)} lower, ${pct(r.counts.one_click, n)} one click away, ${pct(r.counts.absent, n)} not found. Show on the wall.`}
              >
                <span className="flex items-baseline justify-between gap-3 md:block">
                  <span className="text-[15px] text-ink group-hover:text-accent">{r.label}</span>
                  <span className="ml-2 text-[12px] text-faint md:ml-0 md:block">{dimensions[r.dimension]}</span>
                </span>
                <span className="relative flex h-6 w-full overflow-hidden" aria-hidden>
                  {SEGMENTS.map((s) => {
                    const v = r.counts[s.key];
                    if (!v) return null;
                    return (
                      <motion.span
                        key={s.key}
                        className={`h-full origin-left ${s.cls} border-r border-bg`}
                        style={{ width: `${(v / n) * 100}%` }}
                        initial={reduce ? false : { scaleX: 0 }}
                        whileInView={{ scaleX: 1 }}
                        viewport={{ once: true, amount: 0.6 }}
                        transition={{ duration: 0.8, delay: i * 0.025, ease: [0.16, 1, 0.3, 1] }}
                        title={`${POSITION_LABEL[s.key]}: ${pct(v, n)} (${v})`}
                      />
                    );
                  })}
                </span>
                <span className="hidden items-center justify-end gap-1 font-mono text-[13px] text-muted tnum md:flex">
                  <span title={`${onPage} of ${n}`}>{pct(onPage, n)}</span>
                  <ArrowUpRight size={14} weight="bold" className="opacity-0 transition-opacity group-hover:opacity-100" />
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
