// The prompt a visitor copies from a homepage's page, to use with the companion skill.
// It carries measured design traits only: no words, logo or photos from the organisation's site.

import { formatDate } from "./format";
import type { Codebook, DesignProfile, DesignSection, Site } from "./types";

export const SKILL_NAME = "ngo-homepage-design";

const KIND: Record<DesignSection["kind"], string> = {
  plain: "plain background",
  tint: "tinted band",
  dark: "dark band",
  colour: "colour band",
  image: "full-width image",
  gradient: "gradient band",
};

const STYLE: Record<string, string> = { sans: "sans serif", serif: "serif", mono: "monospace", display: "display face", unknown: "unknown style" };

function optLabel(cb: Codebook, code: string, value: string | null): string | null {
  if (!value) return null;
  const opt = cb.codes.find((c) => c.id === code)?.options?.find((o) => o.value === value);
  return (opt?.label ?? value).toLowerCase();
}

export function bandLabel(s: DesignSection): string {
  const role = s.role === "header" ? "Header" : s.role === "hero" ? "Hero" : s.role === "footer" ? "Footer" : null;
  const kind = KIND[s.kind] + (s.fill && s.fill.startsWith("#") && s.kind !== "plain" ? ` (${s.fill})` : "");
  return role ? `${role}, ${kind}` : kind.charAt(0).toUpperCase() + kind.slice(1);
}

function profileLines(d: DesignProfile, cb: Codebook): string[] {
  const p = d.palette;
  const t = d.type;
  const b = d.buttons;
  const h = d.hero;
  const out: string[] = [];
  const colours = [
    `background ${p.background}`,
    p.surface && `surface ${p.surface}`,
    p.text && `text ${p.text}`,
    p.heading && `headings ${p.heading}`,
    p.accent && `accent ${p.accent}${p.accent_text ? ` with ${p.accent_text} text` : ""}`,
  ].filter(Boolean);
  out.push(`Theme: ${d.theme}. Colours: ${colours.join("; ")}.`);
  const fonts = [
    `headings ${t.heading_font ? `${t.heading_font} (${STYLE[t.heading_style]})` : STYLE[t.heading_style]}`,
    `body ${t.body_font ? `${t.body_font} (${STYLE[t.body_style]})` : STYLE[t.body_style]}`,
  ];
  const sizes = [
    t.hero_px && `hero headline ${t.hero_px}px`,
    t.section_px && `section headings ${t.section_px}px`,
    t.body_px && `body ${t.body_px}px`,
  ].filter(Boolean);
  out.push(
    `Type: ${fonts.join(", ")}. ${sizes.length ? `Sizes: ${sizes.join(", ")}. ` : ""}Headings ${
      t.heading_weight ? `weight ${t.heading_weight}, ` : ""
    }${t.hero_case === "uppercase" ? "in uppercase" : "in normal case"}, ${t.tracking} letter spacing.`,
  );
  if (b.shape) {
    out.push(
      `Buttons: ${b.style ?? "filled"}, ${b.shape === "square" ? "square corners" : b.shape === "pill" ? "pill shaped" : `rounded corners (${b.radius_px}px)`}${
        b.case === "uppercase" ? ", uppercase labels" : ""
      }${b.weight ? `, weight ${b.weight}` : ""}.`,
    );
  }
  const head = [
    d.header.menu_links != null && `${d.header.menu_links} menu links`,
    d.header.position === "fixed" || d.header.position === "sticky" ? "stays at the top while scrolling" : null,
  ].filter(Boolean);
  if (head.length) out.push(`Header: ${head.join(", ")}.`);
  const hero = [
    `${h.layout}, ${h.align === "centred" ? "centred text" : `${h.align}-aligned text`}`,
    h.height && `about ${h.height}px tall`,
    optLabel(cb, "hero_subject", h.subject) && `the visual shows ${optLabel(cb, "hero_subject", h.subject)}`,
    optLabel(cb, "lead_frame", h.leads_with) && `leads with ${optLabel(cb, "lead_frame", h.leads_with)}`,
    optLabel(cb, "primary_cta", h.cta) && `main call to action: ${optLabel(cb, "primary_cta", h.cta)}`,
    h.headline_words && `headline of about ${h.headline_words} words`,
  ].filter(Boolean);
  out.push(`Hero: ${hero.join("; ")}.`);
  out.push("Sections, top to bottom:");
  d.sections.forEach((s, i) => {
    out.push(`${i + 1}. ${bandLabel(s)}, about ${s.height}px${s.holds.length ? `: ${s.holds.join(", ")}` : ""}`);
  });
  out.push(
    `Length: about ${Math.round(d.length_screens)} screens, about ${d.words_per_screen} words per screen.${
      d.images.corners ? ` Images have ${d.images.corners}.` : ""
    }`,
  );
  return out;
}

export function buildPrompt(site: Site, cb: Codebook): string | null {
  const d = site.design;
  if (!d) return null;
  const credit = `Design inspired by the homepage of ${site.name} (${site.domain}). Built with AI assistance.`;
  return [
    `Use the ${SKILL_NAME} skill to build a one-page website for my organisation as a single HTML artifact.`,
    "",
    `Borrow the design of the ${site.name} homepage (${site.domain}), as NGO Siteseeing measured it on ${formatDate(site.captured_at)}: its layout, colour mood, type scale, hero and section order. Do not use its name, logo, photos or text anywhere except in the footer credit.`,
    "",
    "About my organisation (fill in before sending):",
    "- Name: [your organisation]",
    "- What we do, for whom and where: [one or two sentences]",
    "- The one action we want visitors to take: [for example donate, volunteer or sign up]",
    "- Our brand colours, if any: [hex codes, or none]",
    "",
    "Design profile:",
    ...profileLines(d, cb),
    "",
    `Footer credit (keep it): "${credit}"`,
  ].join("\n");
}
