"""Rewrite the committed data files with credentials redacted (see redact.py). Safe to re-run."""

from __future__ import annotations

import json

from .paths import CAPTURES, LABELS, SITE_DATA
from .redact import redact, redact_text


def run() -> None:
    changed = 0
    files = 0
    for root in (CAPTURES, LABELS, SITE_DATA):
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if path.suffix not in (".json", ".md") or not path.is_file():
                continue
            files += 1
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".json":
                obj = json.loads(text)
                clean = redact(obj)
                if clean == obj:
                    continue
                # keep each file's existing layout: compact files stay compact
                indent = 1 if text.lstrip().startswith(("{\n", "[\n")) else None
                sep = None if indent else (",", ":") if '":' in text[:200] and '": ' not in text[:200] else None
                path.write_text(json.dumps(clean, indent=indent, ensure_ascii=False, separators=sep), encoding="utf-8")
            else:
                clean_text = redact_text(text)
                if clean_text == text:
                    continue
                path.write_text(clean_text, encoding="utf-8")
            changed += 1
            print(f"redacted {path.relative_to(CAPTURES.parent.parent)}")
    print(f"{changed} of {files} files changed")
