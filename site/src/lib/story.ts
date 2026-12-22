// Builds the wall's scroll story from the exported summary. Every number is computed, none typed.
import type { Codebook, StoryStep, Summary } from "./types";

// "a, b and c"
const joinList = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
const joinOr = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")}, or ${xs[xs.length - 1]}`);

// How category options read inside a sentence ("14% open with an appeal to give or act").
const PHRASE: Record<string, Record<string, string>> = {
  lead_frame: {
    problem: "a problem",
    solution: "what they do",
    ask: "an appeal to give or act",
    identity: "their name or a slogan",
    news: "news or a campaign",
    other: "something else",
  },
  primary_cta: {
    donate: "a donate button",
    learn: "\u201cLearn more\u201d",
    action: "\u201cTake action\u201d",
    join: "an invitation to join or volunteer",
    subscribe: "a newsletter sign-up",
    partner: "a pitch to partners",
    get_help: "a way to get help",
    buy: "a way to buy or book",
    none: "nothing in particular",
  },
  hero_subject: {
    people_served: "the people they serve",
    workers: "staff or volunteers at work",
    crowd_action: "a crowd or protest",
    officials: "officials or leaders",
    supporters: "donors, supporters or celebrities",
    people_other: "other people",
    place: "a place, landscape or animals",
    objects: "objects",
    graphic: "graphics or text",
    none: "no image",
  },
};
const phrase = (code: string, value: string, label: string) => PHRASE[code]?.[value] ?? label.toLowerCase();

function positionCounts(summary: Summary, code: string) {
  const c = summary.codes[code] ?? {};
  return {
    fs: c.first_screen ?? 0,
    lower: c.lower ?? 0,
    click: c.one_click ?? 0,
    absent: c.absent ?? 0,
  };
}

function categoryRanking(summary: Summary, codebook: Codebook, code: string) {
  const def = codebook.codes.find((c) => c.id === code);
  const counts = summary.codes[code] ?? {};
  return (def?.options ?? [])
    .map((o) => ({ value: o.value, label: o.label, n: counts[o.value] ?? 0 }))
    .filter((o) => o.n > 0)
    .sort((a, b) => b.n - a.n);
}

export function buildSteps(summary: Summary, codebook: Codebook): StoryStep[] {
  const N = summary.n_sites;
  const C = summary.n_coded;
  // Share of coded homepages, rounded; never shows 0% for a real case.
  const pc = (n: number) => {
    const v = (100 * n) / Math.max(1, C);
    return n > 0 && v < 1 ? "under 1%" : `${Math.round(v)}%`;
  };
  const steps: StoryStep[] = [
    {
      id: "intro",
      mode: { kind: "grid", sort: "hue" },
      title: `${N.toLocaleString("en")} homepages, cut off where the screen ends.`,
      body: "Each tile is the first screen a desktop browser showed, before any scrolling. Here they are sorted by colour.",
    },
  ];

  if (C > 0) {
    const d = positionCounts(summary, "donate_ask");
    const cta = categoryRanking(summary, codebook, "primary_cta");
    const donateMain = cta.find((o) => o.value === "donate")?.n ?? 0;
    const otherCta = cta.filter((o) => o.value !== "donate");
    if (d.fs === C) {
      steps.push({
        id: "donate",
        mode: { kind: "category", code: "primary_cta" },
        title: "Every homepage asks for money before you scroll.",
        body:
          `On ${pc(donateMain)}, donating is also the biggest button on the screen.` +
          (otherCta.length ? ` On ${joinList(otherCta.slice(0, 3).map((o) => `${pc(o.n)} it is ${phrase("primary_cta", o.value, o.label)}`))}.` : ""),
      });
    } else {
      steps.push({
        id: "donate",
        mode: { kind: "position", code: "donate_ask" },
        title: `${pc(d.fs)} ask for money before you scroll.`,
        body:
          (d.lower ? `${pc(d.lower)} ask further down the page. ` : "") +
          (d.absent ? `${pc(d.absent)} never ask on the homepage.` : "The rest ask further down the page."),
      });
    }

    const lead = categoryRanking(summary, codebook, "lead_frame");
    if (lead.length) {
      const [top, ...rest] = lead;
      steps.push({
        id: "lead",
        mode: { kind: "category", code: "lead_frame" },
        title: `${pc(top.n)} open with ${phrase("lead_frame", top.value, top.label)}.`,
        body: rest.length
          ? `${joinList(rest.slice(0, 3).map((o, i) => `${pc(o.n)} ${i === 0 ? "start " : ""}with ${phrase("lead_frame", o.value, o.label)}`))}. Headline and hero image were read together.`
          : "Headline and hero image were read together.",
      });
    }

    const subj = categoryRanking(summary, codebook, "hero_subject");
    const served = subj.find((o) => o.value === "people_served");
    if (subj.length) {
      const others = subj.filter((o) => o.value !== "people_served").slice(0, 3);
      steps.push({
        id: "subject",
        mode: { kind: "category", code: "hero_subject" },
        title: served ? `${pc(served.n)} put the people they serve in the hero image.` : "None lead with a picture of the people they serve.",
        body: others.length ? `Others show ${joinOr(others.map((o) => `${phrase("hero_subject", o.value, o.label)} (${pc(o.n)})`))}.` : "",
      });
    }

    const r = positionCounts(summary, "claim_reach");
    steps.push({
      id: "reach",
      mode: { kind: "position", code: "claim_reach" },
      title: `${pc(r.fs + r.lower)} say how many people they have reached.`,
      body: `${pc(r.fs)} put that number on the first screen and ${pc(r.lower)} further down. ${pc(r.absent)} give no count.`,
    });

    const e = positionCounts(summary, "ev_external");
    steps.push({
      id: "evidence",
      mode: { kind: "position", code: "ev_external" },
      title: `${pc(e.fs + e.lower)} cite outside research or an evaluation on the homepage.`,
      body: (e.click ? `Another ${pc(e.click)} link to it from the menu or footer. ` : "") + `${pc(e.absent)} show none.`,
    });

    const f = positionCounts(summary, "financials");
    steps.push({
      id: "financials",
      mode: { kind: "position", code: "financials" },
      title: `${pc(f.fs + f.lower)} show financial information on the homepage itself.`,
      body: `${pc(f.click)} link to it from the menu or footer. ${pc(f.absent)} do neither.`,
    });
  }

  steps.push({
    id: "explore",
    mode: { kind: "grid", sort: "hue" },
    title: "Sort them your way.",
    body: C > 0 ? "Group the homepages by any label, or pick one to see where it appears on each page." : "Labels are not ready yet. Sort by name, colour or page length.",
  });
  return steps;
}
