"use client";

// Scroll-driven story over a sticky wall, ending in free exploration.
// Steps are invisible sentinels in the scroll flow; the active one sets the wall's arrangement.

import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { wallStore, useWallStore } from "@/lib/wallStore";
import type { StoryStep, Tile, WallMode, Atlas } from "@/lib/types";
import type { CodeInfo } from "./layout";

const WallCanvas = dynamic(() => import("./WallCanvas"), { ssr: false });

interface Props {
  tiles: Tile[];
  atlas?: Atlas | null;
  steps: StoryStep[];
  info: Record<string, CodeInfo>;
  presence: { id: string; label: string; dimension: string }[];
  categories: { id: string; label: string }[];
  dimensions: Record<string, string>;
  coded: boolean;
}

const SORTS: { key: "name" | "hue" | "screens"; label: string }[] = [
  { key: "name", label: "Name" },
  { key: "hue", label: "Colour" },
  { key: "screens", label: "Page length" },
];

export default function WallStory({ tiles, atlas, steps, info, presence, categories, dimensions, coded }: Props) {
  const [active, setActive] = useState(0);
  const sentinels = useRef<(HTMLDivElement | null)[]>([]);
  const { override } = useWallStore();
  const [exploreMode, setExploreMode] = useState<WallMode>({ kind: "grid", sort: "hue" });
  const explore = active === steps.length - 1;

  useEffect(() => {
    if (override) setExploreMode(override);
  }, [override]);

  useEffect(() => {
    const obs = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) setActive(Number((e.target as HTMLElement).dataset.step));
        }
      },
      { rootMargin: "-50% 0px -50% 0px" },
    );
    sentinels.current.forEach((el) => el && obs.observe(el));
    return () => obs.disconnect();
  }, [steps.length]);

  const step = steps[active] ?? steps[0];
  const mode = explore ? exploreMode : step.mode;
  const highlight = explore ? null : (step.highlight ?? null);
  const focusCode = mode.kind === "grid" ? null : mode.code;

  const setMode = (m: WallMode) => {
    wallStore.set({ override: null });
    setExploreMode(m);
  };

  const presenceByDim = useMemo(() => {
    const out: Record<string, { id: string; label: string }[]> = {};
    for (const p of presence) (out[p.dimension] ??= []).push(p);
    return out;
  }, [presence]);

  const stepVh = 100;
  return (
    <section id="wall" aria-label="The wall of homepages" className="relative" style={{ height: `${(steps.length + 1) * stepVh}vh` }}>
      {/* sentinels */}
      <div className="pointer-events-none absolute inset-x-0 top-0" aria-hidden>
        {steps.map((s, i) => (
          <div
            key={s.id}
            id={i === steps.length - 1 ? "wall-explore" : undefined}
            ref={(el) => {
              sentinels.current[i] = el;
            }}
            data-step={i}
            className="absolute left-0 w-px"
            style={{ top: `${i * stepVh}vh`, height: `${i === steps.length - 1 ? 2 * stepVh : stepVh}vh` }}
          />
        ))}
      </div>

      <div className="sticky top-0 grid min-h-[100dvh] grid-rows-[auto_1fr] md:h-[100dvh] md:grid-cols-[minmax(320px,400px)_1fr] md:grid-rows-1">
        {/* Panel */}
        <div className="relative z-10 flex flex-col justify-end border-b border-line bg-bg px-5 pb-6 pt-5 md:justify-center md:border-b-0 md:border-r md:px-10 md:pb-10">
          {!explore ? (
            <div key={step.id} className="swap-enter max-w-[34ch]">
              <h2 className="text-2xl font-semibold leading-[1.1] tracking-tight text-ink md:text-[34px]">{step.title}</h2>
              <p className="mt-4 text-[15px] leading-relaxed text-muted">{step.body}</p>
              <p className="mt-6 hidden font-mono text-[11px] text-faint md:block">
                {active + 1} of {steps.length}
              </p>
            </div>
          ) : (
            <div key="explore" className="swap-enter">
              <h2 className="text-2xl font-semibold leading-[1.1] tracking-tight text-ink md:text-[34px]">{step.title}</h2>
              <p className="mt-3 text-[15px] leading-relaxed text-muted">{step.body}</p>

              <div className="mt-6 space-y-5 text-sm">
                <fieldset>
                  <legend className="mb-2 text-[13px] text-faint">Sort all homepages by</legend>
                  <div className="flex flex-wrap gap-1.5">
                    {SORTS.map((s) => (
                      <Chip key={s.key} on={mode.kind === "grid" && mode.sort === s.key} onClick={() => setMode({ kind: "grid", sort: s.key })}>
                        {s.label}
                      </Chip>
                    ))}
                  </div>
                </fieldset>
                {coded && (
                  <>
                    <fieldset>
                      <legend className="mb-2 text-[13px] text-faint">Group by</legend>
                      <div className="flex flex-wrap gap-1.5">
                        {categories.map((c) => (
                          <Chip key={c.id} on={mode.kind === "category" && mode.code === c.id} onClick={() => setMode({ kind: "category", code: c.id })}>
                            {c.label}
                          </Chip>
                        ))}
                      </div>
                    </fieldset>
                    <label className="block">
                      <span className="mb-2 block text-[13px] text-faint">Where it appears on the page</span>
                      <select
                        className="w-full border border-line bg-surface px-3 py-2.5 text-ink"
                        value={mode.kind === "position" ? mode.code : ""}
                        onChange={(e) => e.target.value && setMode({ kind: "position", code: e.target.value })}
                      >
                        <option value="">Pick one</option>
                        {Object.entries(presenceByDim).map(([dim, list]) => (
                          <optgroup key={dim} label={dimensions[dim] ?? dim}>
                            {list.map((p) => (
                              <option key={p.id} value={p.id}>
                                {p.label}
                              </option>
                            ))}
                          </optgroup>
                        ))}
                      </select>
                    </label>
                  </>
                )}
              </div>
              <p className="mt-6 text-[13px] text-faint">Click a homepage to see its labels and the evidence for each.</p>
            </div>
          )}
        </div>

        {/* Canvas */}
        <div className="relative min-h-[62dvh] md:min-h-0">
          <WallCanvas tiles={tiles} atlas={atlas} mode={mode} info={info} highlight={highlight} focusCode={focusCode} />
        </div>
      </div>

      {/* Keyboard and screen-reader access to every homepage */}
      <nav aria-label="All homepages" className="sr-only">
        <ul>
          {tiles.map((t) => (
            <li key={t.id}>
              <Link href={`/site/${t.id}/`}>{t.name}</Link>
            </li>
          ))}
        </ul>
      </nav>
    </section>
  );
}

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={on}
      className={`border px-2.5 py-1.5 text-[13px] leading-none transition-[background-color,color,border-color] duration-200 active:translate-y-px ${
        on ? "border-accent-fill bg-accent-fill text-accent-ink" : "border-line text-ink hover:border-ink/40"
      }`}
    >
      {children}
    </button>
  );
}
