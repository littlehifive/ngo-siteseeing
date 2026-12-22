---
name: ngo-homepage-design
description: Builds a one-page website for the user's own organisation, as a single HTML artifact, in the visual style of an NGO homepage that NGO Siteseeing catalogued. Use when the user pastes a prompt or "design profile" from NGO Siteseeing, or asks for a nonprofit or charity homepage that borrows another NGO site's layout, colours, type and section order. It borrows design traits only and never copies the original organisation's name, logo, photos or text.
---

# NGO homepage design

The user gives you two things: a design profile measured from a real NGO homepage, and some facts about their own organisation. You build their homepage in that style. The result belongs to the user. The original organisation is credited in the footer and nowhere else.

## Inputs

**The design profile** comes from NGO Siteseeing, usually inside a prompt that starts "Use the ngo-homepage-design skill". It has these lines: Theme and Colours, Type, Buttons, Header, Hero, a numbered list of Sections from top to bottom, Length, and a Footer credit. `references/profile.md` explains every field.

**The user's organisation:** name, what it does (for whom and where), the one action visitors should take, and brand colours if any. If the prompt still shows the square-bracket placeholders, ask once for these four facts in one short message. If the user wants to go ahead without them, use clearly marked placeholders such as `[Your organisation]`.

## Rules

1. Never use the original organisation's name, logo, photos, illustrations, slogans or text. The only exception is the footer credit line. Do not fetch, hotlink or describe images from the original site.
2. Keep the footer credit line exactly as the profile gives it.
3. Never invent facts about the user's organisation: no figures, quotes, partner names, awards or press. Where the section map calls for one, put a visible placeholder such as `[number] people reached` or `[Quote from someone you work with]`, so the user knows to replace it.
4. Use the user's own image URLs if they give them. Otherwise use plain placeholder blocks in the palette, each labelled with the photo that belongs there (for example "Photo: the people you serve, at work"). Do not use stock photos of people standing in for the people an organisation serves.
5. Meet WCAG AA contrast, use semantic landmarks (`header`, `nav`, `main`, `footer`), give every image alt text, show visible focus styles and respect `prefers-reduced-motion`.

## Workflow

1. **Read the profile.** List the palette roles, type sizes, button shape, hero layout and the section map. Read `references/profile.md` if any field is unclear.
2. **Set the palette.** Put the profile colours into CSS custom properties: `--bg`, `--surface`, `--text`, `--heading`, `--accent`, `--accent-text`, plus `--dark` if a section is a dark band. If the user gave brand colours, put their main colour in `--accent` (and `--accent-text` for legible text on it) and keep the profile's neutrals. Check every text and background pair for contrast and adjust lightness, not hue, until it passes.
3. **Choose fonts.** If a named font is on Google Fonts, load it from there. Otherwise pick a free font of the same style from the table in `references/profile.md`. Use at most two families.
4. **Set the type scale.** Use the profile's hero, section-heading and body sizes at desktop widths. Scale the hero and section headings down with `clamp()` so the hero headline fits in two or three lines on a 390px phone. Keep body text at 16px or more.
5. **Build the page in the profile's order:** header, hero, each section in the numbered list, then the footer. For each section use the band kind (plain, tint, dark, colour, image or gradient) and build what it "holds" with the patterns in `references/sections.md`. Sections with nothing listed get the user's own content: what they do, how it works, or a closing call to action. Treat the pixel heights as proportions, not fixed heights. On phones, let content set the height.
6. **Write the copy** from the user's facts, in plain sentences. Keep the hero headline near the word count in the profile. Use one call to action label for the main action everywhere on the page.
7. **Check the page** against `references/checks.md` before you reply.

## Output

One self-contained HTML file: inline CSS, a Google Fonts link if needed, and at most a few lines of JavaScript for a mobile menu. Make it responsive down to 360px wide. After the artifact, add two or three short lines: what the user should replace (the placeholders and image blocks), and a reminder to review the page for accuracy and accessibility before publishing.
