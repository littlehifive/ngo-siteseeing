import Link from "next/link";
import { asset } from "@/lib/asset";
import type { Codebook, Site, Summary } from "@/lib/types";

interface Cell {
  code: string;
  title: string;
  span: string;
  thumbs: boolean;
}

const CELLS: Cell[] = [
  { code: "lead_frame", title: "What the first screen leads with", span: "md:col-span-4", thumbs: true },
  { code: "primary_cta", title: "What the main button says", span: "md:col-span-2", thumbs: false },
  { code: "hero_media", title: "What kind of hero image", span: "md:col-span-2", thumbs: true },
  { code: "hero_subject", title: "Who or what is in it", span: "md:col-span-2", thumbs: false },
  { code: "primary_audience", title: "Who the page seems to be talking to", span: "md:col-span-2", thumbs: false },
];

export default function CategoryBento({ summary, codebook, sites }: { summary: Summary; codebook: Codebook; sites: Site[] }) {
  const n = summary.n_coded;
  return (
    <div className="grid grid-cols-1 gap-px bg-line md:grid-cols-6">
      {CELLS.map((cell) => {
        const def = codebook.codes.find((c) => c.id === cell.code);
        const counts = summary.codes[cell.code] ?? {};
        const opts = (def?.options ?? [])
          .map((o) => ({ ...o, n: counts[o.value] ?? 0 }))
          .filter((o) => o.n > 0)
          .sort((a, b) => b.n - a.n);
        const top = opts[0];
        const examples = top ? sites.filter((s) => s.codes[cell.code]?.value === top.value).slice(0, cell.span.includes("4") ? 6 : 3) : [];
        return (
          <div key={cell.code} className={`flex flex-col bg-bg p-6 md:p-8 ${cell.span}`}>
            <h3 className="text-[17px] font-semibold tracking-tight text-ink">{cell.title}</h3>
            <ul className="mt-5 space-y-2.5">
              {opts.map((o, i) => (
                <li key={o.value} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1">
                  <span className="text-[14px] text-muted">{o.label}</span>
                  <span className="font-mono text-[13px] text-ink tnum" title={`${o.n} of ${n}`}>
                    {o.n > 0 && (100 * o.n) / Math.max(n, 1) < 0.5 ? "<1" : Math.round((100 * o.n) / Math.max(n, 1))}%
                  </span>
                  <span
                    className={`col-span-2 block h-1.5 ${i === 0 ? "bg-accent-fill" : "bg-ink/25"}`}
                    style={{ width: `${(o.n / Math.max(n, 1)) * 100}%` }}
                    aria-hidden
                  />
                </li>
              ))}
            </ul>
            {cell.thumbs && top && examples.length > 0 && (
              <div className="mt-auto pt-6">
                <p className="mb-2 text-[12px] text-faint">{top.label}, for example</p>
                <div className={`grid gap-1.5 ${cell.span.includes("4") ? "grid-cols-3 md:grid-cols-6" : "grid-cols-3"}`}>
                  {examples.map((s) => (
                    <Link key={s.id} href={`/site/${s.id}/`} className="group block" aria-label={s.name}>
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={asset(s.shots.thumb)}
                        alt={`First screen of ${s.name}`}
                        width={480}
                        height={300}
                        loading="lazy"
                        className="aspect-[16/10] w-full object-cover transition-transform duration-300 group-hover:-translate-y-0.5"
                      />
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
