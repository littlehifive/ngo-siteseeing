import Link from "next/link";
import { ArrowDown } from "@phosphor-icons/react/dist/ssr";
import CategoryBento from "@/components/CategoryBento";
import { Footer, Nav } from "@/components/Chrome";
import ColorStrip from "@/components/ColorStrip";
import HeroMosaic from "@/components/HeroMosaic";
import Ladder, { type LadderRow } from "@/components/Ladder";
import BorrowBand from "@/components/skill/BorrowBand";
import WallStory from "@/components/wall/WallStory";
import type { CodeInfo } from "@/components/wall/layout";
import { getAtlas, getCodebook, getSites, getSummary, toTiles } from "@/lib/data";
import { captureWhen } from "@/lib/format";
import { buildSteps } from "@/lib/story";

export default function Home() {
  const sites = getSites();
  const codebook = getCodebook();
  const summary = getSummary();
  const tiles = toTiles(sites, codebook);
  const steps = buildSteps(summary, codebook);
  const info: Record<string, CodeInfo> = Object.fromEntries(
    codebook.codes.map((c) => [
      c.id,
      { label: c.label, type: c.type, oneClick: c.links === "one_click", options: c.options?.map((o) => ({ value: o.value, label: o.label })) },
    ]),
  );
  const presence = codebook.codes.filter((c) => c.type === "presence").map((c) => ({ id: c.id, label: c.label, dimension: c.dimension }));
  const categories = codebook.codes.filter((c) => c.type === "category").map((c) => ({ id: c.id, label: c.label }));
  const coded = summary.n_coded > 0;

  const ladder: LadderRow[] = presence
    .map((p) => {
      const c = summary.codes[p.id] ?? {};
      return {
        ...p,
        counts: { first_screen: c.first_screen ?? 0, lower: c.lower ?? 0, one_click: c.one_click ?? 0, absent: c.absent ?? 0, uncertain: c.uncertain ?? 0 },
      };
    })
    // Ordered by the share shown beside each row (on the homepage at all), then by first screen.
    .sort(
      (a, b) =>
        b.counts.first_screen + b.counts.lower - (a.counts.first_screen + a.counts.lower) ||
        b.counts.first_screen - a.counts.first_screen,
    );

  const when = captureWhen(summary.captured_from, summary.captured_to);

  // The hero drifts 30 first screens, spread across the sample rather than the first 30 by name.
  const mStep = Math.max(1, Math.floor(tiles.length / 30));
  const mosaic = tiles.filter((t, i) => i % mStep === 0 && t.thumb).slice(0, 30);

  // Eight homepages with design profiles, spread across the colour wheel.
  const hueOf = new Map(tiles.map((t) => [t.id, t.hue]));
  const designed = sites.filter((s) => s.design).sort((a, b) => (hueOf.get(a.id) ?? -1) - (hueOf.get(b.id) ?? -1));
  const step = Math.max(1, Math.floor(designed.length / 8));
  const borrow = designed
    .filter((_, i) => i % step === 0)
    .slice(0, 8)
    .map((s) => {
      const p = s.design!.palette;
      return { id: s.id, name: s.name, thumb: s.shots.thumb, colors: [p.background, p.surface, p.heading, p.accent].filter(Boolean) as string[] };
    });

  return (
    <>
      <Nav />
      <main>
        {/* Hero */}
        <section className="relative mx-auto grid max-w-[1400px] items-center gap-10 px-5 pb-16 pt-12 md:min-h-[calc(100dvh-4rem)] md:grid-cols-[1fr_1.05fr] md:px-10 md:pb-10 md:pt-16">
          <div className="relative z-10 max-w-[560px]">
            <h1 className="text-5xl font-semibold leading-[1.02] tracking-tighter text-ink md:text-[72px]">What NGOs put on the first screen</h1>
            <p className="mt-6 max-w-[44ch] text-lg leading-relaxed text-muted">
              {summary.n_sites.toLocaleString("en")} NGO homepages, captured {when}. Two AI models recorded what each one shows and where.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-3">
              <a
                href="#wall"
                className="inline-flex items-center gap-2 bg-accent-fill px-5 py-3 text-[15px] font-medium text-accent-ink transition-transform active:translate-y-px"
              >
                See the wall
                <ArrowDown size={16} weight="bold" />
              </a>
              <Link href="/method/" className="inline-flex items-center gap-2 border border-line px-5 py-3 text-[15px] text-ink hover:border-ink/40">
                Read the method
              </Link>
            </div>
          </div>
          <div className="relative h-[46vh] md:h-[calc(100dvh-9rem)]">
            <HeroMosaic tiles={mosaic} />
          </div>
        </section>

        <WallStory
          atlas={getAtlas()}
          tiles={tiles}
          steps={steps}
          info={info}
          presence={presence}
          categories={categories}
          dimensions={codebook.dimensions}
          coded={coded}
        />

        {coded && (
          <section id="findings" className="mx-auto max-w-[1400px] px-5 py-24 md:px-10 md:py-32">
            <div className="max-w-[62ch]">
              <h2 className="text-4xl font-semibold leading-[1.05] tracking-tighter md:text-5xl">Where things turn up</h2>
              <p className="mt-4 text-[17px] leading-relaxed text-muted">
                The share of homepages that show each item on the first screen, further down the page, one click away, or not at all.
                Click a row to highlight those homepages on the wall.
              </p>
            </div>
            <div className="mt-12">
              <Ladder rows={ladder} n={summary.n_coded} dimensions={codebook.dimensions} />
            </div>
          </section>
        )}

        {coded && (
          <section className="border-y border-line">
            <div className="mx-auto max-w-[1400px] px-5 pt-20 md:px-10 md:pt-28">
              <h2 className="max-w-[20ch] text-4xl font-semibold leading-[1.05] tracking-tighter md:text-5xl">Five choices above the fold</h2>
              <p className="mt-4 max-w-[58ch] text-[17px] leading-relaxed text-muted">
                Every homepage makes these choices before the visitor scrolls.
              </p>
            </div>
            <div className="mx-auto mt-12 max-w-[1400px] px-0 pb-20 md:px-10 md:pb-28">
              <CategoryBento summary={summary} codebook={codebook} sites={sites} />
            </div>
          </section>
        )}

        <section className="mx-auto max-w-[1400px] px-5 py-24 md:px-10 md:py-32">
          <div className="max-w-[62ch]">
            <h2 className="text-4xl font-semibold leading-[1.05] tracking-tighter md:text-5xl">What colours they use</h2>
            <p className="mt-4 text-[17px] leading-relaxed text-muted">
              Each column shows the main colours of one homepage&rsquo;s first screen, sorted by hue and measured directly from the
              screenshot.
            </p>
          </div>
          <div className="mt-12">
            <ColorStrip items={sites.map((s) => ({ id: s.id, name: s.name, hue: hueOf.get(s.id) ?? -1, swatches: (s.computed.colors_first_screen ?? []).slice(0, 5) }))} />
          </div>
        </section>

        <BorrowBand sites={borrow} />
      </main>
      <Footer />
    </>
  );
}
