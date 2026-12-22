# Coder task: one batch

You are one of two independent coders. Your coder id and your site ids are in the message that
sent you here.

1. Read `pipeline/codebook/coder_instructions.md` and `pipeline/codebook/codebook.yaml` in full
   before your first site, and follow them exactly.
2. For each site id: read `data/captures/<id>/page.md`, look at every screenshot segment in
   `data/raw/<id>/seg/`, and write `data/labels/<coder id>/<id>.json`.
3. Validate each file from the repo root with
   `cd pipeline && uv run siteseeing validate --coder <coder id> --site <id>`, and fix every error.
   Read each warning and fix it if it points at a real mistake.
4. Work alone. Do not open any other folder under `data/labels/`, and do not edit any file other
   than your own label files.

Your final reply is read by a script-minded coordinator, so keep it under 80 words: one line per
site, `<id>: OK` or `<id>: <n> warnings (<short reason>)`, then at most two codebook problems you
ran into, one line each.
