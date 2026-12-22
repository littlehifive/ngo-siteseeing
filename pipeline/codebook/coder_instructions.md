# Coder instructions

You are coding NGO homepages for ngo-siteseeing, a study of what NGOs choose to present on their
homepage. You describe what is on the page. You do not judge whether the organisation is good, or
whether its claims are true.

Work from the repository root. For each site id you are given, read the inputs, decide whether the
site is in scope, code every item in the codebook, write one JSON file, and validate it.

## Inputs for a site

- `pipeline/codebook/codebook.yaml`: the codes. Read it once, carefully, before your first site,
  starting with the `rules` at the top, which apply to every code. Where a code lists the link
  labels that count, other labels do not.
- `data/captures/<id>/page.md`: everything visible on the desktop homepage, with ids:
  - **Blocks** `b1, b2, ...`: text blocks with `y` (pixels from the top of the page), font size,
    region (header, nav, main, footer). The first screen is `y < 900`.
  - **Links** `l1, l2, ...`: links and buttons with their labels and targets.
  - **Images** `i1, i2, ...`: images, logos and videos with alt text, size and position.
  - **Segments** `s0, s1, ...`: the screenshot images listed below, with the y range each covers.
- Screenshots in `data/raw/<id>/seg/`: `s0.jpg` is the first screen, exactly what a desktop visitor
  sees before scrolling. `s1.jpg`, `s2.jpg`, ... show the rest of the page from top to bottom.
  **Look at every segment.** Logos, photos and pictured people often exist only in the images.

## Scope

The study covers donor-funded social-impact organisations anywhere in the world: programme-delivery
NGOs and advocacy organisations. Record your decision as a top-level `scope` object:
`{"in_scope": true, "reason": "<one sentence>"}`, or when the site is out of scope,
`{"in_scope": false, "reason": "<one sentence>", "excluded_as": "<kind>"}`. The kinds, with a
definition of each, are under `scope.excluded_as` at the top of the codebook:

- `foundation`: a grantmaking foundation, a fiscal sponsor or intermediary that administers money
  for others, or a group whose main work is raising money for other charities
- `university_school`: a university, college, school or group of schools
- `hospital`: a hospital or clinic run as a health provider
- `congregation`: a religious congregation, or a ministry whose main work is evangelism
- `think_tank`: a research-only think tank, research publisher or standards body
- `membership`: a body whose main work serves its own members (professional bodies, trade and sector
  associations, unions, national umbrella bodies, clubs)
- `government`: a government, multilateral or intergovernmental body, or a body attached to one
- `company`: a for-profit company, including a for-profit social enterprise
- `not_org_site`: not the organisation's homepage: a lapsed domain now serving a blog, shop or
  spam, or a parked domain, error page or login wall. A lapsed domain may still show the brand
  name, so judge by the content.
- `inactive`: the archive site of an organisation that has closed, or of a finished project
- `other`: anything else out of scope

Where the line falls:

- Faith-based NGOs that run programmes are in scope; ministries whose main work is religious are not.
- Networks are in scope when their main work is programmes or advocacy for people outside the
  membership (a women's rights network, a humanitarian network that runs a pooled fund for
  members' responses). They are out when their main work serves the members themselves.
- Environmental, animal-welfare and heritage charities are in scope. Arts, sports, events and
  literary-prize bodies are in only when their main stated purpose is social (inclusion, poverty,
  rights); otherwise `other`.
- Funders that also run their own programmes are in scope.

The reason names the kind of organisation and what on the page shows it ("Grantmaking foundation:
b12 'we fund 200 partners'"). If unsure, decide and say why. Code every code as usual either way.

## Output

Write `data/labels/<coder>/<id>.json`, where `<coder>` is the coder id given in your task:

```json
{
  "site_id": "<id>",
  "coder": "<coder>",
  "model": "<model name given in your task>",
  "codebook_version": "1.0",
  "scope": {"in_scope": true, "reason": "Programme-delivery NGO: b10 says it sends cash to families in poverty."},
  "codes": {
    "headline": {"value": "Send money directly to the extreme poor", "evidence": [{"ref": "b9", "quote": "Send money directly to the extreme poor"}]},
    "says_who": {"present": true, "evidence": [{"ref": "b10", "quote": "families living in extreme poverty"}]},
    "says_where": {"present": false, "evidence": []},
    "claim_reach": {"present": true, "value": "over 1.5 million people", "evidence": [{"ref": "b40", "quote": "over 1.5 million people"}]},
    "financials": {"present": true, "evidence": [{"ref": "l88", "quote": "Financials"}]},
    "lead_frame": {"value": "ask", "evidence": [{"ref": "b9", "quote": "1.5x your gift"}]},
    "hero_media": {"value": "photo", "evidence": [{"ref": "s0", "note": "full-bleed photo of a woman and child, right two-thirds"}]},
    "people_pictured": {"present": true, "evidence": [{"ref": "i2", "note": "photo of a woman holding a child"}]}
  },
  "observations": [
    "Short notes on what this homepage emphasises that the codebook does not capture."
  ]
}
```

Every code in the codebook must appear in `codes`, with these fields:

| Code type | Fields |
|---|---|
| `presence` | `present` (true/false), `evidence` (list; empty when false). Add `value` when the code has `value: true`. |
| `category` | `value` (one of the code's option values), `evidence` (1 or 2 items). Add `label` with the button text for `primary_cta`. |
| `text` | `value` (verbatim text, or null), `evidence` (the block it came from, or `s0` if the text is drawn in an image; empty when null). |

## Evidence rules

Each evidence item is one of:

| ref | Required fields | Use for |
|---|---|---|
| `b12` | `quote`: a verbatim substring of that block's text, copied exactly | Anything said in text. A quote may run across up to three adjacent blocks (`b12`, `b13`, `b14`): cite the first. |
| `l7` | `quote`: the link label (optional but preferred) | Menu, footer and button links |
| `i3` | `note`: what the image shows | Photos, logos, seals, videos in the image list |
| `s2` | `note`: what you see and where in the segment | Visual things not in the image list (background photos, logo walls drawn as one image). A `headline` drawn inside an image and missing from Blocks: cite `s0` and copy the text into `value`. |

1. **Quotes must be exact.** The pipeline checks every quote against the page text, character for
   character apart from case and spacing (curly and straight quotes, and different dashes, count as
   the same character). A quote that is not found is discarded, and a `present:
   true` with no surviving evidence counts as unsupported.
2. **Presence codes cover the whole homepage**, not just the first screen. **Cite the highest instance
   on the page first.** The pipeline computes where a signal sits (first
   screen, lower on the page, one click away) from your evidence. If the signal appears on the first
   screen, you must cite that instance. Give at most three evidence items per code.
3. **Links for `links: one_click` codes.** If the content itself is on the homepage, cite the content.
   If it is not, but a menu or footer link points to it (for example a footer link "Financials"),
   set `present: true` and cite the link. If neither, `present: false`.
4. **Links for `links: on_page` codes.** A link or button can itself be the signal (a "Donate" button
   is a donation ask). Cite it. A link to a page about the topic ("Our partners", "Stories") is not
   the thing itself and does not count.
5. **Pop-ups and banners** count for presence codes and sit on the first screen. For the headline and
   the category codes, follow the pop-up rule at the top of the codebook. Ignore cookie banners.
6. **Check where a link goes.** A menu label alone can mislead: read its target in the Links list
   before citing it.
7. When unsure whether something meets a definition, follow the rules and the include and exclude
   lists. If it is still unclear, decide, and mention the case in `observations`.

## Observations

Add 3 to 6 short notes per site about what this homepage emphasises or does that the codebook does
not capture (a recurring element, an unusual framing, a pattern you expect elsewhere). The codebook is
frozen at v1.0, so these do not change the codes for this round; they feed the write-up and the next
version. Do not repeat what the codes already record. Note especially anything the homepage presents
that no code captures.

## Independence

Another coder is coding the same sites. Do not open, list or search anything under `data/labels/`
except the file you are writing. Do not read the final screenshots in `site/`.

## Validate before you finish

After writing each file, run from the repository root:

```sh
uv run --project pipeline siteseeing validate --coder <coder> --site <id>
```

Fix every error and re-run until it reports `OK`. Warnings about individual evidence items mean a
quote or reference failed: fix it or remove it.
