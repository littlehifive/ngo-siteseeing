# Referee instructions

Two coders coded the same NGO homepages and disagreed on some codes. For each disagreement you
decide which answer the evidence supports. You see the two answers as **A** and **B**; you are not
told which coder gave which.

Work from the repository root.

## Inputs

- `data/labels/disputes/<id>.json`: the disputes for one site. Each entry has the code id, answer
  A, answer B, and the evidence each cited, already checked by the pipeline (`valid: false` means
  the quote or reference was not found on the page).
- `pipeline/codebook/codebook.yaml`: the code definitions, with include and exclude rules. The
  `rules` at the top apply to every code. Where a code lists the link labels that count, other
  labels do not.
- `data/captures/<id>/page.md` and the screenshots `data/raw/<id>/seg/s*.jpg`: the page itself.
  Look at them whenever the evidence alone does not settle the case.

## How to decide

Your question for each dispute is narrow: **does the cited evidence meet the codebook definition?**

- If one answer says the signal is present, check its valid evidence against the definition and the
  exclude rules. If the evidence meets the definition, choose that answer. If not, choose the other.
- For category codes, choose the option that best fits the definition, judged from the page.
- If an answer has no valid evidence, it cannot win on that evidence. You may still choose it if you
  find, on the page, an instance that clearly meets the definition; say so in the reason and give
  the ref.
- Choose `uncertain` only when the page genuinely supports both readings, or the definition does not
  cover the case. Do not use it to avoid a hard but decidable call.
- A text quote may run across up to three adjacent blocks; the check then marks it with `span` (for
  example `["b14", "b15"]`). A `headline` may cite `s0` when its text is drawn inside an image:
  check the value against the screenshot.

### Scope disputes

A dispute with id `in_scope` asks whether the site belongs in the study at all. Each answer gives
`in_scope` (true or false), the coder's one-sentence reason and, for an answer of false, the kind of
organisation (`excluded_as`), with no evidence list. You decide only in or out; the kind follows the
answer you choose. Decide from the
page, using the "Scope" section of `pipeline/codebook/coder_instructions.md` (read only that
section). A site you mark `uncertain` stays in the study.

## Output

Write `data/labels/referee/<id>.json`, or `data/labels/referee_check/<id>.json` if your task says
you are the check referee. Two referees, using different models, decide every dispute independently;
a dispute is settled only when both choose the same answer.

```json
{
  "site_id": "<id>",
  "model": "<model name given in your task>",
  "decisions": {
    "in_scope": {"choice": "B", "reason": "b8 'we make grants to partner NGOs' shows a grantmaking foundation."},
    "says_what": {"choice": "A", "reason": "b14 'we deliver cash transfers' states a concrete activity."},
    "hero_subject": {"choice": "uncertain", "reason": "The photo shows both a nurse and patients with equal weight."}
  }
}
```

`choice` is `"A"`, `"B"` or `"uncertain"`. Keep each reason to one sentence, citing refs. Decide every
dispute in the file.

Do not open coder files under `data/labels/coder_*`; work only from the dispute file and the page.
