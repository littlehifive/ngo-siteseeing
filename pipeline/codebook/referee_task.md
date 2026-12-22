# Referee task: one batch

You are one of two independent referees. Your folder (`referee` or `referee_check`), your model name
and your site ids are in the message that sent you here.

1. Read `pipeline/codebook/referee_instructions.md` in full, and `pipeline/codebook/codebook.yaml`,
   before your first site. Follow them exactly.
2. For each site id: read `data/labels/disputes/<id>.json`, check the page
   (`data/captures/<id>/page.md` and `data/raw/<id>/seg/`) whenever the evidence alone does not
   settle a dispute, and write `data/labels/<your folder>/<id>.json` with a decision for every
   dispute in the file.
3. Work alone. Do not open `data/labels/coder_*`, the other referee's folder or `data/labels/final`,
   and do not edit any file other than your own decision files.

Your final reply is read by a script-minded coordinator, so keep it under 60 words: one line per
site, `<id>: <n> decided, <m> uncertain`, then at most one codebook problem you ran into.
