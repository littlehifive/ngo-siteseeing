import type { Metadata } from "next";
import { Footer, Nav } from "@/components/Chrome";
import { getCodebook, getScorecard, getSummary } from "@/lib/data";
import { AUTHOR, DISCLAIMER, REPO, issueUrl } from "@/lib/config";
import { formatDate } from "@/lib/format";

export const metadata: Metadata = { title: "Method" };

const STEPS = [
  {
    t: "Capture",
    d: "A script checks robots.txt, then opens each homepage in a 1440 by 900 browser window and again at phone size. It closes cookie notices and country pickers but leaves donation pop-ups up, since the organisation chose to show those first. It saves the screenshots and the position of every block of text, image and link.",
  },
  {
    t: "Measure",
    d: "Anything that can be counted is counted by code: page length, words, images, menu links, and the main colours of the first screen.",
  },
  {
    t: "Code",
    d: "Two different Claude models label every homepage separately, following a written codebook. Each label has to point at something on the page: a quote, a link, an image, or a patch of the screenshot.",
  },
  {
    t: "Check",
    d: "A script, not a model, checks that every quote really is on the page. It then uses the cited evidence to work out where each thing sits. If the evidence doesn't hold up, the label is thrown out.",
  },
  {
    t: "Referee",
    d: "When the coders disagree, two referees (again one of each model) see both answers, marked A and B so they can't tell who said what. Each picks the answer that fits the definition. The answer stands only if both pick it; otherwise the label is marked uncertain.",
  },
];

const ROLE: Record<string, string> = {
  coder_a: "Coder A",
  coder_b: "Coder B",
  referee: "Referee 1",
  referee_check: "Referee 2",
};

export default function MethodPage() {
  const sc = getScorecard();
  const cb = getCodebook();
  const summary = getSummary();
  const labelOf = Object.fromEntries(cb.codes.map((c) => [c.id, c.label]));
  const dimOf = Object.fromEntries(cb.codes.map((c) => [c.id, c.dimension]));
  const rows = sc ? [...sc.codes].sort((a, b) => cb.codes.findIndex((c) => c.id === a.code) - cb.codes.findIndex((c) => c.id === b.code)) : [];

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-[1400px] px-5 py-16 md:px-10 md:py-24">
        <h1 className="max-w-[18ch] text-5xl font-semibold leading-[1.02] tracking-tighter md:text-6xl">How this was made</h1>
        <p className="mt-6 max-w-[62ch] text-lg leading-relaxed text-muted">
          These {summary.n_sites} homepages were picked by hand: some large international NGOs, some advocacy groups, and a set of
          organisations based in the Global South. All were captured on {summary.captured_to ? formatDate(summary.captured_to) : ""}. It&rsquo;s
          a first slice before a bigger sample, and it doesn&rsquo;t stand for NGOs in general.
        </p>

        <ol className="mt-16 grid gap-px bg-line md:grid-cols-5">
          {STEPS.map((s) => (
            <li key={s.t} className="bg-bg p-6 md:pr-8">
              <h2 className="text-lg font-semibold tracking-tight">{s.t}</h2>
              <p className="mt-3 text-[14px] leading-relaxed text-muted">{s.d}</p>
            </li>
          ))}
        </ol>

        <section className="mt-24 grid gap-10 md:grid-cols-[1fr_2fr]">
          <div>
            <h2 className="text-3xl font-semibold leading-tight tracking-tight">Scorecard</h2>
            <p className="mt-4 text-[15px] leading-relaxed text-muted">
              Agreement is how often the two coders gave the same answer, before any refereeing. Kappa adjusts that for agreement you&rsquo;d get by
              chance, and only applies to yes-or-no codes. Anything under {sc ? Math.round(sc.agreement_bar * 100) : 80}% is underlined and gets reworded
              or dropped in the next round.
            </p>
            {sc && (
              <dl className="mt-8 space-y-3 text-[14px]">
                {Object.entries(sc.models).map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-4 border-b border-line pb-2">
                    <dt className="text-muted">{ROLE[k] ?? k}</dt>
                    <dd className="text-ink">{v}</dd>
                  </div>
                ))}
                <div className="flex justify-between gap-4 border-b border-line pb-2">
                  <dt className="text-muted">Average agreement</dt>
                  <dd className="font-mono text-ink tnum">{Math.round(sc.mean_agreement * 100)}%</dd>
                </div>
              </dl>
            )}
          </div>
          <div className="overflow-x-auto">
            {!sc ? (
              <p className="text-muted">The scorecard appears once coding is finished.</p>
            ) : (
              <table className="w-full min-w-[560px] text-left text-[14px]">
                <thead className="text-[12px] text-faint">
                  <tr className="border-b border-line">
                    <th className="py-2 pr-4 font-normal">Code</th>
                    <th className="py-2 pr-4 text-right font-normal">Agreement</th>
                    <th className="py-2 pr-4 text-right font-normal">Kappa</th>
                    <th className="py-2 pr-4 text-right font-normal">Disputes</th>
                    <th className="py-2 text-right font-normal">Uncertain</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => {
                    const newDim = i === 0 || dimOf[rows[i - 1].code] !== dimOf[r.code];
                    return (
                      <tr key={r.code} className={newDim ? "border-t border-line" : ""}>
                        <td className="py-1.5 pr-4">
                          {newDim && <span className="block pt-3 text-[12px] text-faint">{cb.dimensions[dimOf[r.code]]}</span>}
                          <span className="text-ink">{labelOf[r.code] ?? r.code}</span>
                        </td>
                        <td className={`py-1.5 pr-4 text-right align-bottom font-mono tnum ${r.weak ? "text-ink underline decoration-accent-fill decoration-2 underline-offset-4" : "text-muted"}`}>
                          {Math.round(r.agreement * 100)}%
                        </td>
                        <td className="py-1.5 pr-4 text-right align-bottom font-mono text-muted tnum">{r.kappa === null ? "-" : r.kappa.toFixed(2)}</td>
                        <td className="py-1.5 pr-4 text-right align-bottom font-mono text-muted tnum">{r.disputes}</td>
                        <td className="py-1.5 text-right align-bottom font-mono text-muted tnum">{r.uncertain}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </section>

        <section className="mt-24 grid gap-10 md:grid-cols-[1fr_2fr]">
          <h2 className="text-3xl font-semibold leading-tight tracking-tight">What this can&rsquo;t tell you</h2>
          <ul className="max-w-[68ch] space-y-4 text-[15px] leading-relaxed text-muted">
            <li>
              This is about what homepages say, not what organisations do. Claims are recorded, not checked. And if something isn&rsquo;t
              on the homepage, that doesn&rsquo;t mean the organisation doesn&rsquo;t have it.
            </li>
            <li>
              The checks catch made-up quotes and coders who disagree. They can&rsquo;t catch a definition that both models misread the same
              way, and no person has gone through the labels.
            </li>
            {sc?.referee_lean?.referee && sc.referee_lean.referee_check && (
              <li>
                Referees can favour their own model. Out of {sc.disputes} disputes, Referee 1 ({sc.models.referee}) sided with the{" "}
                {sc.models.coder_b} coder {sc.referee_lean.referee.coder_b} times, and Referee 2 ({sc.models.referee_check}) did{" "}
                {sc.referee_lean.referee_check.coder_b} times. So a dispute only counts as settled when both referees agree. They did on{" "}
                {sc.referees_agreed}.
              </li>
            )}
            <li>
              This is the first version of the codebook, and two codes are too loose. &ldquo;Leadership named&rdquo; counts any staff member
              who is named or pictured. Menu links are taken at their word, so a &ldquo;Take action&rdquo; link counts as an advocacy ask
              even when it goes to a donation page. Both get fixed in the next version.
            </li>
            <li>Each homepage was captured once. Sites change, and plenty swap their hero image with every campaign.</li>
            <li>
              Only English homepages are coded, and a hand-picked sample leans toward well-known organisations. The numbers describe these{" "}
              {summary.n_sites} sites and nothing wider.
            </li>
          </ul>
        </section>

        <section className="mt-24 grid gap-10 border-t border-line pt-12 md:grid-cols-[1fr_2fr]">
          <h2 className="text-3xl font-semibold leading-tight tracking-tight">Who and why</h2>
          <div className="max-w-[68ch] space-y-4 text-[15px] leading-relaxed text-muted">
            <p>
              {AUTHOR} made this to look at how NGOs present themselves on their own websites, and what patterns show up when you put a lot
              of homepages side by side. {DISCLAIMER}
            </p>
            <p>
              The code, codebook ({cb.version}) and data are{" "}
              <a className="text-ink underline decoration-line underline-offset-4 hover:decoration-ink" href={REPO}>
                on GitHub
              </a>
              . To correct a label or remove an organisation,{" "}
              <a className="text-ink underline decoration-line underline-offset-4 hover:decoration-ink" href={issueUrl("Correction or removal request")}>
                open an issue
              </a>
              .
            </p>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
