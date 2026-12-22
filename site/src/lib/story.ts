// Builds the wall's scroll story from the exported summary. Every number is computed, none typed.
import type { Codebook, StoryStep, Summary } from "./types";

const agree = (n: number, one: string, many: string) => (n === 1 ? one : many);

// "a, b and c"
const joinList = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
const joinOr = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")}, or ${xs[xs.length - 1]}`);

// How category options read inside a sentence ("14 open by asking you to give or act").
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
  const steps: StoryStep[] = [
    {
      id: "intro",
      mode: { kind: "grid", sort: "hue" },
      title: `${N} homepages, cut off where the screen ends.`,
      body: `Each tile is what a desktop browser showed before anyone scrolled. For now they're sorted by colour.`,
    },
  ];

  if (C > 0) {
    const d = positionCounts(summary, "donate_ask");
    const cta = categoryRanking(summary, codebook, "primary_cta");
    const donateMain = cta.find((o) => o.value === "donate")?.n ?? 0;
    const otherCta = cta.filter((o) => o.value !== "donate");
    if (d.fs === C) {
      // Everyone asks on the first screen, so the telling split is whether giving is the main button.
      steps.push({
        id: "donate",
        mode: { kind: "category", code: "primary_cta" },
        title: `All ${C} ask for money before you scroll.`,
        body:
          `On ${donateMain} of them, donating is also the biggest button on the screen.` +
          (otherCta.length
            ? ` On ${joinList(otherCta.map((o) => `${o.n} it's ${phrase("primary_cta", o.value, o.label)}`))}.`
            : ""),
      });
    } else {
      steps.push({
        id: "donate",
        mode: { kind: "position", code: "donate_ask" },
        title: `${d.fs} of ${C} ${agree(d.fs, "asks", "ask")} for money before you scroll.`,
        body:
          (d.lower ? `${d.lower} more ${agree(d.lower, "asks", "ask")} further down the page. ` : "") +
          (d.absent ? `${d.absent} never ${agree(d.absent, "asks", "ask")} on the homepage.` : "The rest ask further down the page."),
      });
    }

    const lead = categoryRanking(summary, codebook, "lead_frame");
    if (lead.length) {
      const [top, ...rest] = lead;
      steps.push({
        id: "lead",
        mode: { kind: "category", code: "lead_frame" },
        title: `${top.n} ${agree(top.n, "opens", "open")} with ${phrase("lead_frame", top.value, top.label)}.`,
        body:
          (rest.length
            ? `${joinList(rest.slice(0, 3).map((o, i) => `${o.n} ${i === 0 ? agree(o.n, "starts", "start") + " " : ""}with ${phrase("lead_frame", o.value, o.label)}`))}. `
            : "") + "The coders read the headline and the hero image together to decide.",
      });
    }

    const subj = categoryRanking(summary, codebook, "hero_subject");
    const served = subj.find((o) => o.value === "people_served");
    if (subj.length) {
      const others = subj.filter((o) => o.value !== "people_served").slice(0, 3);
      steps.push({
        id: "subject",
        mode: { kind: "category", code: "hero_subject" },
        title: served
          ? `${served.n} ${agree(served.n, "puts", "put")} the people ${agree(served.n, "it serves", "they serve")} in the hero image.`
          : "None lead with a picture of the people they serve.",
        body: others.length ? `Others show ${joinOr(others.map((o) => `${phrase("hero_subject", o.value, o.label)} (${o.n})`))}.` : "",
      });
    }

    const r = positionCounts(summary, "claim_reach");
    steps.push({
      id: "reach",
      mode: { kind: "position", code: "claim_reach" },
      title: `${r.fs + r.lower} ${agree(r.fs + r.lower, "says", "say")} how many people ${agree(r.fs + r.lower, "it has", "they have")} reached.`,
      body: `${r.fs} ${agree(r.fs, "puts", "put")} that number on the first screen and ${r.lower} further down. ${r.absent} give no count at all.`,
    });

    const e = positionCounts(summary, "ev_external");
    steps.push({
      id: "evidence",
      mode: { kind: "position", code: "ev_external" },
      title: `${e.fs + e.lower} ${agree(e.fs + e.lower, "mentions", "mention")} outside research or an evaluation on the homepage.`,
      body:
        (e.click ? `Another ${e.click} ${agree(e.click, "links", "link")} to it from the menu or footer. ` : "") +
        `The coders found nothing on ${e.absent}, which doesn't mean those organisations have never been evaluated.`,
    });

    const f = positionCounts(summary, "financials");
    steps.push({
      id: "financials",
      mode: { kind: "position", code: "financials" },
      title: `${f.fs + f.lower} ${agree(f.fs + f.lower, "puts", "put")} financial information on the homepage itself.`,
      body: `${f.click} ${agree(f.click, "links", "link")} to it from the menu or footer. ${f.absent} do neither.`,
    });
  }

  steps.push({
    id: "explore",
    mode: { kind: "grid", sort: "hue" },
    title: "Sort them however you like.",
    body: C > 0 ? "Group the homepages by any label, or pick one to see where it turns up on each page." : "The labels aren't ready yet, so for now you can sort by name, colour or page length.",
  });
  return steps;
}
