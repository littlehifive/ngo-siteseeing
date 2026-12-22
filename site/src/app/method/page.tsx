import type { Metadata } from "next";
import { Footer, Nav } from "@/components/Chrome";
import { getCodebook, getScorecard, getSummary } from "@/lib/data";
import { AUTHOR, DISCLAIMER, REPO, issueUrl } from "@/lib/config";
import { captureWhen } from "@/lib/format";
import type { Codebook, ScorecardRow, Summary } from "@/lib/types";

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

const LIST_NAME: Record<string, string> = {
  iati: "the IATI registry of NGOs that publish aid data",
  wikidata: "Wikidata",
};

function drawnCount(s: Summary): number {
  return Object.entries(s.sample ?? {}).reduce((n, [k, v]) => (k === "hand_picked" ? n : n + v), 0);
}

function sampleSentence(s: Summary): string {
  const hand = s.sample?.hand_picked ?? s.n_sites;
  const drawn = drawnCount(s);
  const handDesc = "some large international NGOs, some advocacy groups, and a set of organisations based in the Global South";
  if (!drawn) return `These ${s.n_sites} homepages were picked by hand: ${handDesc}.`;
  const lists = Object.keys(s.sample ?? {})
    .filter((k) => k !== "hand_picked")
    .map((k) => LIST_NAME[k] ?? k);
  const listText = lists.length > 1 ? `${lists.slice(0, -1).join(", ")} and ${lists[lists.length - 1]}` : lists[0];
  return `Of these ${s.n_sites} homepages, ${drawn} were drawn at random from ${listText}. The other ${hand} were picked by hand: ${handDesc}.`;
}

/** "(mostly membership bodies and funders)", from the kinds the coders gave out-of-scope sites. */
function outOfScopeKinds(s: Summary, cb: Codebook): string {
  const labelOf = Object.fromEntries((cb.excluded_as ?? []).map((o) => [o.value, o.label]));
  const kinds = Object.entries(s.out_of_scope_kinds ?? {})
    .filter(([k, n]) => n > 0 && labelOf[k])
    .sort((a, b) => b[1] - a[1]);
  if (!kinds.length) return "membership bodies, funders and the like";
  const total = s.set_aside?.out_of_scope ?? 0;
  if (kinds.length === 1 || kinds[0][1] * 2 >= total) return `mostly ${labelOf[kinds[0][0]]}`;
  return `mostly ${labelOf[kinds[0][0]]} and ${labelOf[kinds[1][0]]}`;
}

function setAsideSentence(s: Summary, cb: Codebook): string {
  const a = s.set_aside ?? {};
  const total = Object.values(a).reduce((n, v) => n + v, 0);
  if (!total) return "";
  // Lists with commas inside their items read better with a comma before the last "and".
  const join = (xs: string[]) =>
    xs.length > 1 ? `${xs.slice(0, -1).join(", ")}${xs.length > 2 ? "," : ""} and ${xs[xs.length - 1]}` : xs[0];
  const notWanted = [
    a.not_english ? `${a.not_english} weren\u2019t in English` : "",
    a.out_of_scope ? `${a.out_of_scope} turned out not to be NGOs in scope (${outOfScopeKinds(s, cb)})` : "",
    a.inactive
      ? a.inactive === 1
        ? "one was the archive site of an organisation or project that has closed"
        : `${a.inactive} were archive sites of organisations or projects that have closed`
      : "",
    a.duplicate ? `${a.duplicate === 1 ? "one" : a.duplicate} redirected to another organisation\u2019s homepage that was already in the set` : "",
  ].filter(Boolean);
  const noPage = [
    a.capture_failed ? `${a.capture_failed} wouldn\u2019t load` : "",
    a.unavailable ? `${a.unavailable} were error pages, placeholders or parked domains` : "",
    a.not_org_site ? `${a.not_org_site === 1 ? "one address now belongs" : `${a.not_org_site} addresses now belong`} to someone else` : "",
    a.robots ? `${a.robots} ask automated visitors to stay away in their robots.txt, so we left them alone` : "",
  ].filter(Boolean);
  const noPageN = (a.capture_failed ?? 0) + (a.unavailable ?? 0) + (a.not_org_site ?? 0) + (a.robots ?? 0);
  let out = `Another ${total} sites were on the lists but aren\u2019t shown here.`;
  if (notWanted.length) out += ` Of those, ${join(notWanted)}.`;
  if (noPage.length) out += ` We have no usable page for ${notWanted.length ? `the other ${noPageN}` : "any of them"}: ${join(noPage)}.`;
  return out;
}

/** Names the two codes the coders agreed on least, from the scorecard. */
function weakestSentence(version: string, rows: ScorecardRow[], labelOf: Record<string, string>): string {
  const [a, b] = [...rows].sort((x, y) => x.agreement - y.agreement);
  const pa = Math.round(a.agreement * 100);
  const pb = Math.round(b.agreement * 100);
  const agree = pa === pb ? `${pa}% agreement on each` : `${pa}% and ${pb}% agreement`;
  const unc =
    a.uncertain === b.uncertain
      ? `${a.uncertain} homepages are still marked uncertain on each`
      : `${a.uncertain} and ${b.uncertain} homepages are still marked uncertain`;
  const next = version.startsWith("0.") ? " Version 1.0 of the codebook adds tie-breaks for both." : "";
  return `The coders agreed least on \u201c${labelOf[a.code]}\u201d and \u201c${labelOf[b.code]}\u201d: ${agree}, and ${unc}.${next}`;
}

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
          {sampleSentence(summary)} All were captured {captureWhen(summary.captured_from, summary.captured_to)}.{" "}
          {setAsideSentence(summary, cb)}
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
                Referees can favour their own model. Of {sc.disputes} disputes, Referee 1 ({sc.models.referee}) backed the{" "}
                {sc.models.coder_b} coder in {sc.referee_lean.referee.coder_b}; Referee 2 ({sc.models.referee_check}) backed it in{" "}
                {sc.referee_lean.referee_check.coder_b}. A dispute counts as settled only when both referees pick the same answer, which they
                did in {sc.referees_agreed}.
              </li>
            )}
            {sc && rows.length >= 2 && <li>{weakestSentence(sc.codebook_version, rows, labelOf)}</li>}
            <li>Each homepage was captured once. Sites change, and plenty swap their hero image with every campaign.</li>
            <li>
              Only English homepages are coded.{" "}
              {drawnCount(summary) > 0
                ? "Both open lists lean toward larger organisations with the staff to publish data or a Wikipedia page, and the hand-picked ones lean that way even more."
                : "A hand-picked sample leans toward well-known organisations."}{" "}
              The numbers describe these {summary.n_sites} sites and nothing wider.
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
