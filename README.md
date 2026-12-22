# ngo-siteseeing

What do NGOs choose to put on their homepage, what do they leave out, and which choices go together?

ngo-siteseeing captures the homepages of donor-funded social-impact organisations, codes what each one presents and where on the page it appears, and publishes the results as an animated gallery of every homepage plus findings drawn from it.

A personal exploration project by Zezhen Wu, independent of any employer. Inclusion in the sample implies no judgment about an organisation's work or its funding.

## Scope

| Decision | Choice |
|---|---|
| Deliverable | A public site: a gallery of every captured homepage, plus findings. A paper is optional later. |
| Question | What NGOs present on their main website, what they leave out, and which choices co-occur. No outside data is joined in. |
| Scale and impact | Coded as each NGO describes them on its own site, never measured independently. |
| Comparison groups | Derived from the sites themselves (for example, homepages that lead with evidence versus with stories). |
| Population | Donor-funded social-impact organisations worldwide: programme-delivery NGOs and advocacy organisations. |
| Excluded | Grantmaking foundations, universities, hospitals, religious congregations, research-only think tanks, membership associations, government and multilateral agencies, for-profit social enterprises. |
| Sampling frame | Open lists merged and de-duplicated by domain (GlobalGiving partners, IATI NGO publishers, Wikidata), plus 20 to 50 hand-picked anchor organisations. |
| Size | A thin slice of about 30 sites, a pilot of about 200, a first release of about 1,000. |
| Language | English-version homepages are coded. Every site is captured; set-aside sites are counted by language. |
| Pages | The homepage, plus the labels of its menu and footer links. No inner pages in v1. |
| Viewport | Desktop (1440 x 900) is coded. Mobile (390 x 844) is captured but not coded in v1. |
| Snapshot | One dated capture per release. A refresh is a re-run. |

## What gets coded

Each signal is recorded with its position, which is computed from where the evidence sits on the page:

- **First screen**: visible on desktop without scrolling (the top 900 px).
- **Lower on the homepage**.
- **One click away**: only a menu or footer link points to it (for example, a "Financials" link).
- **Absent**.

The seed codebook covers core message, scale claims, impact claims, credibility signals, the ask, transparency, design form (coarse) and beneficiary representation (coarse). User experience is out of scope. Countable measures (page length, word count, images, colours, menu size) are computed without a model.

The codebook is seeded, extended from the coders' open observations on the pilot, then frozen before the release run. See [`pipeline/codebook/`](pipeline/codebook/).

## Pipeline

```
sources -> capture -> compute -> code (two blind AI coders) -> check evidence -> referee -> export -> site
```

1. **Sources**: `data/sources/*.csv`, one row per organisation.
2. **Capture** (Playwright): the homepage is loaded once at desktop size and once at phone size. We keep the full page and the first screen, the HTML, and the positions of every text block, image and link. robots.txt is obeyed. Cookie notices and country choosers are dismissed; donation pop-ups are kept. The first screen is shot before scrolling. For the full page, content that fades in on scroll is made visible and count-up counters show their final number, as a visitor would see them.
3. **Compute**: countable measures, no model involved.
4. **Code**: two different Claude models, run as Claude Code subagents, code each site without seeing each other's answers. Every label must cite evidence: a quoted text block, an image, a link, or a screenshot region.
5. **Check**: code confirms each quote appears verbatim on the page and computes position from where the evidence sits. A label without valid evidence is discarded.
6. **Referee**: two referees, Claude Sonnet and Claude Haiku, decide each disagreement by testing both sides' evidence against the codebook definition, without knowing which coder gave which answer. A dispute is settled only when both referees choose the same answer. The rest are stored as "uncertain". Opus does not referee: in the first slice, an Opus referee sided with the Opus coder much more often than the Sonnet referee did.
7. **Scorecard**: agreement and share uncertain for every code. A weak code is reworded once, then dropped.
8. **Export**: compressed screenshots and JSON for the site.

**What this cannot show:** if every model misreads a definition the same way, all the checks pass. The labels are model-coded and model-cross-checked, not validated against human coding.

## Site

A static Next.js site on GitHub Pages:

- **The wall**: every homepage as a tile on one WebGL canvas, rearranging into groups and charts by signal.
- **Catalog**: every homepage, searchable and filterable by label and by design.
- **Detail pages**: one per organisation, showing where on the homepage each signal was found, plus a measured design profile and a prompt for the companion skill.
- **Skill**: a Claude skill ([`skill/ngo-homepage-design/`](skill/ngo-homepage-design/)) that builds a starting homepage for your own organisation in the style of a catalogued one, without copying its name, logo, photos or text.
- **Findings**: patterns across the sample, each linked to the homepages behind it.
- **Method**: how the data was made, the scorecard, and the limits.

## Practices

- robots.txt is respected. Each homepage is loaded once per viewport. Refusals are skipped and counted.
- Wording is descriptive and dated ("no financial information found on the homepage, captured 21 Dec 2026"). There are no scores or rankings.
- Credentials that a homepage carries in its own markup (map keys, signed image or video links, tokens, meeting passcodes) are replaced with `REDACTED` before capture data is written. `uv run siteseeing scan` checks the repository; the pre-commit hook (`git config core.hooksPath .githooks`) and the deploy workflow refuse files that still contain one.
- Corrections and removal requests: [open an issue](https://github.com/littlehifive/ngo-siteseeing/issues).

## Repo layout

```
data/
  sources/        organisation lists (CSV)
  captures/<id>/  capture metadata, positioned text, computed measures (committed)
  raw/<id>/       full-resolution screenshots and HTML (not committed)
  labels/         coder, referee and final labels
pipeline/         Python: capture, compute, check, reconcile, export
  codebook/       codebook and agent instructions
site/             Next.js front end
skill/            the companion Claude skill
```

## Running

```sh
cd pipeline
uv run playwright install chromium
uv run siteseeing capture --source ../data/sources/anchors.csv
uv run siteseeing compute
uv run siteseeing prepare          # coder packets: positioned text + screenshot segments
# coding is run from Claude Code with subagents (see pipeline/codebook/coder_instructions.md)
uv run siteseeing reconcile        # evidence check + agreement + disputes for the referees
# refereeing is run from Claude Code too: one Sonnet and one Haiku subagent per batch, writing
# data/labels/referee/ and data/labels/referee_check/ (see pipeline/codebook/referee_instructions.md)
uv run siteseeing finalize         # final labels + scorecard
uv run siteseeing export           # site/public/data, site/public/shots and the skill zip

cd ../site
pnpm install
pnpm dev
```
