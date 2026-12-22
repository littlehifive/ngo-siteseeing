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
    d: "A script checks robots.txt, then loads each homepage in a 1440 by 900 browser window and again at phone width. It closes cookie notices and country pickers but leaves donation pop-ups in place, because the organisation chose to show them first. It saves the screenshots and the position of every text block, image and link.",
  },
  {
    t: "Measure",
    d: "Code measures everything countable: page length, word count, images, menu links and the main colours of the first screen. It also reads the page's styles for a design profile.",
  },
  {
    t: "Code",
    d: "Two Claude models label every homepage independently against a written codebook. Each label must cite evidence on the page: a quote, a link, an image or a region of the screenshot.",
  },
  {
    t: "Check",
    d: "A script checks every quote against the page text and uses the cited evidence to locate each item. A label whose evidence fails the check is dropped.",
  },
  {
    t: "Referee",
    d: "When the coders disagree, two referee models see both answers, labelled A and B without saying which coder gave which. Each picks the answer that fits the definition. The answer stands only if both referees pick it. Otherwise the label is marked uncertain.",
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
  const leftOut = Object.values(s.set_aside ?? {}).reduce((n, v) => n + v, 0);
  const opening = leftOut
    ? `The sample held ${(s.n_sites + leftOut).toLocaleString("en-GB")} organisations, and this site shows the homepages of ${s.n_sites}.`
    : `This study shows ${s.n_sites} homepages.`;
  if (!drawn) return `${opening} All were picked by hand: ${handDesc}.`;
  const lists = Object.keys(s.sample ?? {})
    .filter((k) => k !== "hand_picked")
    .map((k) => LIST_NAME[k] ?? k);
  const listText = lists.length > 1 ? `${lists.slice(0, -1).join(", ")} and ${lists[lists.length - 1]}` : lists[0];
  return `${opening} Of those shown, ${share(drawn, s.n_sites)} were drawn at random from ${listText}. The other ${share(hand, s.n_sites)} were picked by hand: ${handDesc}.`;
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
  const join = (xs: string[]) =>
    xs.length > 1 ? `${xs.slice(0, -1).join(", ")}${xs.length > 2 ? "," : ""} and ${xs[xs.length - 1]}` : xs[0];
  const closedOrDup = (a.inactive ?? 0) + (a.duplicate ?? 0);
  const notWanted = [
    a.not_english ? `${share(a.not_english, total)} were not in English` : "",
    a.out_of_scope ? `${share(a.out_of_scope, total)} were not NGOs in scope (${outOfScopeKinds(s, cb)})` : "",
    closedOrDup ? `${share(closedOrDup, total)} were archive sites of closed projects or redirected to a homepage already in the set` : "",
  ].filter(Boolean);
  const noPageN = (a.capture_failed ?? 0) + (a.unavailable ?? 0) + (a.not_org_site ?? 0) + (a.robots ?? 0);
  let out = `Of the ${total} left out, ${join(notWanted)}.`;
  if (noPageN)
    out += ` The other ${share(noPageN, total)} had no usable homepage: the site did not load, showed an error or a parked domain, had passed to someone else, or asked automated visitors to stay away in robots.txt.`;
  return out;
}

/** Names the two codes the coders agreed on least, from the scorecard. */
function weakestSentence(rows: ScorecardRow[], labelOf: Record<string, string>, n: number): string {
  const [a, b] = [...rows].sort((x, y) => x.agreement - y.agreement);
  const pa = Math.round(a.agreement * 100);
  const pb = Math.round(b.agreement * 100);
  return `The coders agreed least on \u201c${labelOf[a.code]}\u201d (${pa}%) and \u201c${labelOf[b.code]}\u201d (${pb}%). The referees left ${pct(a.uncertain, n)} and ${pct(b.uncertain, n)} of homepages uncertain on these two codes.`;
}

const pct = (v: number, n: number) => `${Math.round((100 * v) / Math.max(1, n))}%`;

/** A share for prose: "under 1%" rather than "0%" for small non-zero counts. */
function share(v: number, n: number): string {
  const p = (100 * v) / Math.max(1, n);
  return v > 0 && p < 0.5 ? "under 1%" : `${Math.round(p)}%`;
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
              Agreement is the share of homepages on which the two coders gave the same answer before refereeing. Kappa corrects agreement
              for chance and applies only to yes-or-no codes. Codes below {sc ? Math.round(sc.agreement_bar * 100) : 80}% agreement are underlined;
              read their results with more caution. Disputes and uncertain labels are shares of all coded homepages.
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
                        <td className="py-1.5 pr-4 text-right align-bottom font-mono text-muted tnum">{pct(r.disputes, summary.n_coded)}</td>
                        <td className="py-1.5 text-right align-bottom font-mono text-muted tnum">{pct(r.uncertain, summary.n_coded)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </section>

        <section className="mt-24 grid gap-10 md:grid-cols-[1fr_2fr]">
          <h2 className="text-3xl font-semibold leading-tight tracking-tight">Limits</h2>
          <ul className="max-w-[68ch] space-y-4 text-[15px] leading-relaxed text-muted">
            <li>
              The study records what homepages say. Claims are recorded as stated and are not verified. An item missing from the homepage may
              still exist elsewhere on the site.
            </li>
            <li>
              The checks catch invented quotes and disagreement between coders. They cannot catch a definition that both models misread in
              the same way. Nobody reviewed the labels by hand.
            </li>
            {sc?.referee_lean?.referee && sc.referee_lean.referee_check && (
              <li>
                Referees may favour a model like their own. In disputes, Referee 1 ({sc.models.referee}) sided with the {sc.models.coder_b} coder{" "}
                {pct(sc.referee_lean.referee.coder_b ?? 0, sc.disputes ?? 0)} of the time and Referee 2 ({sc.models.referee_check}){" "}
                {pct(sc.referee_lean.referee_check.coder_b ?? 0, sc.disputes ?? 0)}. A dispute is settled only when both referees choose the same answer,
                which happened in {pct(sc.referees_agreed ?? 0, sc.disputes ?? 0)} of disputes.
              </li>
            )}
            {sc && rows.length >= 2 && <li>{weakestSentence(rows, labelOf, summary.n_coded)}</li>}
            <li>Each homepage was captured once. Sites change, and many rotate their hero image with each campaign.</li>
            <li>
              Only English homepages are coded.{" "}
              {drawnCount(summary) > 0
                ? "Both open lists favour larger organisations that publish aid data or have a Wikipedia page, and the hand-picked organisations favour them further."
                : "A hand-picked sample favours well-known organisations."}{" "}
              The percentages describe these {summary.n_sites.toLocaleString("en")} homepages only.
            </li>
          </ul>
        </section>

        <section className="mt-24 grid gap-10 border-t border-line pt-12 md:grid-cols-[1fr_2fr]">
          <h2 className="text-3xl font-semibold leading-tight tracking-tight">Who and why</h2>
          <div className="max-w-[68ch] space-y-4 text-[15px] leading-relaxed text-muted">
            <p>
              {AUTHOR} built this to study how NGOs present themselves on their own websites and what patterns appear across many homepages.{" "}
              {DISCLAIMER}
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
