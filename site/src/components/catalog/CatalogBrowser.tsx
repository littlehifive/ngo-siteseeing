"use client";

// Search and filter every homepage. Filters live in the URL so a filtered view can be shared.

import Link from "next/link";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { FunnelSimple, MagnifyingGlass, X } from "@phosphor-icons/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { asset } from "@/lib/asset";
import type { CatalogItem, Facet } from "@/lib/types";

interface Props {
  items: CatalogItem[];
  facets: Facet[];
  toggles: { id: string; label: string }[];
}

type Sort = "name" | "long" | "short" | "colour";
const SORTS: { value: Sort; label: string }[] = [
  { value: "name", label: "A to Z" },
  { value: "colour", label: "Colour" },
  { value: "long", label: "Longest page" },
  { value: "short", label: "Shortest page" },
];
const PAGE = 48;

interface State {
  q: string;
  sel: Record<string, string>;
  first: string[];
  sort: Sort;
}

function readUrl(facets: Facet[], toggles: { id: string }[]): State {
  const p = new URLSearchParams(window.location.search);
  const sel: Record<string, string> = {};
  for (const f of facets) {
    const v = p.get(f.key);
    if (v && f.options.some((o) => o.value === v)) sel[f.key] = v;
  }
  const first = (p.get("first") ?? "").split(",").filter((x) => toggles.some((t) => t.id === x));
  const sort = (SORTS.find((s) => s.value === p.get("sort"))?.value ?? "name") as Sort;
  return { q: p.get("q") ?? "", sel, first, sort };
}

function writeUrl(s: State) {
  const p = new URLSearchParams();
  if (s.q) p.set("q", s.q);
  for (const [k, v] of Object.entries(s.sel)) p.set(k, v);
  if (s.first.length) p.set("first", s.first.join(","));
  if (s.sort !== "name") p.set("sort", s.sort);
  const qs = p.toString();
  window.history.replaceState(null, "", qs ? `?${qs}` : window.location.pathname);
}

export default function CatalogBrowser({ items, facets, toggles }: Props) {
  const reduce = useReducedMotion();
  const [state, setState] = useState<State>({ q: "", sel: {}, first: [], sort: "name" });
  const [shown, setShown] = useState(PAGE);
  const [open, setOpen] = useState(false);
  const loaded = useRef(false);
  const sentinel = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setState(readUrl(facets, toggles));
    loaded.current = true;
    // read once on mount
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (loaded.current) writeUrl(state);
    setShown(PAGE);
  }, [state]);

  const results = useMemo(() => {
    const q = state.q.trim().toLowerCase();
    const out = items.filter((it) => {
      if (q && !`${it.name} ${it.domain} ${it.headline ?? ""}`.toLowerCase().includes(q)) return false;
      for (const f of facets) {
        const want = state.sel[f.key];
        if (!want) continue;
        const have = f.source === "code" ? it.v[f.key] : it.d[f.key as keyof CatalogItem["d"]];
        if (have !== want) return false;
      }
      for (const c of state.first) if (it.v[c] !== "first_screen") return false;
      return true;
    });
    const by: Record<Sort, (a: CatalogItem, b: CatalogItem) => number> = {
      name: (a, b) => a.name.localeCompare(b.name),
      long: (a, b) => b.screens - a.screens,
      short: (a, b) => a.screens - b.screens,
      colour: (a, b) => (a.hue < 0 ? 999 : a.hue) - (b.hue < 0 ? 999 : b.hue),
    };
    return out.sort(by[state.sort]);
  }, [items, facets, state]);

  // load more as the end of the grid comes into view
  useEffect(() => {
    const el = sentinel.current;
    if (!el) return;
    const io = new IntersectionObserver((e) => {
      if (e[0].isIntersecting) setShown((n) => Math.min(n + PAGE, results.length));
    }, { rootMargin: "800px" });
    io.observe(el);
    return () => io.disconnect();
  }, [results.length]);

  const active = Object.keys(state.sel).length + state.first.length + (state.q ? 1 : 0);
  const share = items.length ? Math.round((results.length / items.length) * 100) : 0;
  const set = (patch: Partial<State>) => setState((s) => ({ ...s, ...patch }));
  const pick = (key: string, value: string) =>
    setState((s) => {
      const sel = { ...s.sel };
      if (sel[key] === value) delete sel[key];
      else sel[key] = value;
      return { ...s, sel };
    });
  const toggle = (id: string) =>
    setState((s) => ({ ...s, first: s.first.includes(id) ? s.first.filter((x) => x !== id) : [...s.first, id] }));
  const clear = () => setState((s) => ({ ...s, q: "", sel: {}, first: [] }));

  const filters = (
    <div className="space-y-7">
      <fieldset>
        <legend className="text-[13px] font-medium text-ink">On the first screen</legend>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {toggles.map((t) => (
            <Chip key={t.id} on={state.first.includes(t.id)} onClick={() => toggle(t.id)}>
              {t.label}
            </Chip>
          ))}
        </div>
      </fieldset>
      {facets.map((f) => (
        <fieldset key={f.key}>
          <legend className="text-[13px] font-medium text-ink">{f.label}</legend>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {f.options.map((o) => (
              <Chip key={o.value} on={state.sel[f.key] === o.value} onClick={() => pick(f.key, o.value)}>
                {o.label}
              </Chip>
            ))}
          </div>
        </fieldset>
      ))}
    </div>
  );

  return (
    <div className="mx-auto max-w-[1400px] px-5 pb-24 md:px-10">
      <div className="sticky top-0 z-20 -mx-5 border-b border-line bg-bg/90 px-5 py-4 backdrop-blur md:-mx-10 md:px-10">
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-[220px] flex-1">
            <label htmlFor="cat-q" className="text-[13px] text-muted">
              Search names, web addresses and headlines
            </label>
            <div className="mt-1.5 flex h-11 items-center gap-2 border border-line bg-surface px-3 focus-within:border-ink">
              <MagnifyingGlass size={18} className="text-muted" />
              <input
                id="cat-q"
                type="search"
                value={state.q}
                onChange={(e) => set({ q: e.target.value })}
                className="h-full w-full bg-transparent text-[15px] text-ink outline-none placeholder:text-faint"
                placeholder="for example: water, refugees, Kenya"
                autoComplete="off"
              />
            </div>
          </div>
          <div>
            <label htmlFor="cat-sort" className="text-[13px] text-muted">
              Sort
            </label>
            <select
              id="cat-sort"
              value={state.sort}
              onChange={(e) => set({ sort: e.target.value as Sort })}
              className="mt-1.5 block h-11 border border-line bg-surface px-3 text-[15px] text-ink outline-none focus:border-ink"
            >
              {SORTS.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            onClick={() => setOpen((o) => !o)}
            aria-expanded={open}
            className="inline-flex h-11 items-center gap-2 border border-line px-4 text-[15px] text-ink lg:hidden"
          >
            <FunnelSimple size={18} />
            Filters{active ? ` (${active})` : ""}
          </button>
        </div>
        <p className="mt-3 text-[14px] text-muted" aria-live="polite">
          <span className="font-mono text-ink tnum">{results.length.toLocaleString("en-GB")}</span> homepages
          {active > 0 && <span>, {share}% of the catalog</span>}
          {active > 0 && (
            <button type="button" onClick={clear} className="ml-3 inline-flex items-center gap-1 text-ink underline decoration-line underline-offset-4 hover:decoration-ink">
              <X size={13} />
              Clear filters
            </button>
          )}
        </p>
        <AnimatePresence initial={false}>
          {open && (
            <motion.div
              initial={reduce ? false : { height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
              className="overflow-hidden lg:hidden"
            >
              <div className="max-h-[60dvh] overflow-y-auto py-5">{filters}</div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <div className="mt-8 grid gap-10 lg:grid-cols-[260px_minmax(0,1fr)]">
        <aside className="hidden lg:block">
          <div className="sticky top-44 max-h-[calc(100dvh-12rem)] overflow-y-auto pb-10 pr-2">{filters}</div>
        </aside>

        <div>
          {results.length === 0 ? (
            <div className="border border-dashed border-line px-6 py-16 text-center">
              <p className="text-lg text-ink">No homepage matches these filters.</p>
              <button type="button" onClick={clear} className="mt-4 inline-flex h-10 items-center bg-accent-fill px-4 text-[14px] font-medium text-accent-ink">
                Clear filters
              </button>
            </div>
          ) : (
            <ul className="grid grid-cols-2 gap-x-4 gap-y-8 md:grid-cols-3 2xl:grid-cols-4">
              <AnimatePresence mode="popLayout" initial={false}>
                {results.slice(0, shown).map((it, i) => (
                  <motion.li
                    key={it.id}
                    layout={reduce ? false : "position"}
                    initial={reduce ? false : { opacity: 0, y: 14 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={reduce ? undefined : { opacity: 0, scale: 0.96 }}
                    transition={{ duration: 0.35, delay: reduce ? 0 : Math.min(i % PAGE, 12) * 0.02, ease: [0.16, 1, 0.3, 1] }}
                  >
                    <Card it={it} />
                  </motion.li>
                ))}
              </AnimatePresence>
            </ul>
          )}
          <div ref={sentinel} aria-hidden className="h-px" />
        </div>
      </div>
    </div>
  );
}

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={onClick}
      className={`px-2.5 py-1 text-[13px] transition-colors ${on ? "bg-ink text-bg" : "border border-line text-muted hover:border-ink hover:text-ink"}`}
    >
      {children}
    </button>
  );
}

function Card({ it }: { it: CatalogItem }) {
  return (
    <Link href={`/site/${it.id}/`} className="group block">
      <div className="relative aspect-[16/10] overflow-hidden border border-line bg-surface" style={{ backgroundColor: it.colors[0] }}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={asset(it.thumb)}
          alt=""
          loading="lazy"
          decoding="async"
          className="h-full w-full object-cover object-top transition-transform duration-500 ease-[cubic-bezier(0.16,1,0.3,1)] group-hover:scale-[1.04]"
        />
      </div>
      <div className="mt-2.5 flex h-1.5" aria-hidden>
        {it.colors.map((c, i) => (
          <span key={i} className="flex-1" style={{ background: c }} />
        ))}
      </div>
      <p className="mt-2 text-[15px] font-medium leading-snug text-ink group-hover:underline group-hover:decoration-line group-hover:underline-offset-4">{it.name}</p>
      <p className="text-[13px] text-faint">{it.domain}</p>
    </Link>
  );
}
