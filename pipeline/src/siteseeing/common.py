"""Shared helpers: codebook loading, text normalisation, JSON IO."""

from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import yaml

from .paths import CAPTURES, CODEBOOK_DIR
from .redact import redact

POSITIONS = ["first_screen", "lower", "one_click", "absent"]
POSITION_RANK = {p: i for i, p in enumerate(POSITIONS)}


@lru_cache(maxsize=1)
def codebook() -> dict:
    return yaml.safe_load((CODEBOOK_DIR / "codebook.yaml").read_text())


def codes() -> list[dict]:
    return codebook()["codes"]


def code_map() -> dict[str, dict]:
    return {c["id"]: c for c in codes()}


_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2032": "'",
                         "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u2033": '"',
                         "\u2013": "-", "\u2014": "-", "\u2011": "-", "\u2212": "-", "\u00a0": " ",
                         "\u2026": "..."})
_ZW = re.compile(r"[\u200b-\u200f\u2060\ufeff]")


def norm(s: str | None) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s).translate(_QUOTES)
    s = _ZW.sub("", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj) -> None:
    """Every committed JSON file goes through here, with credentials redacted (see redact.py)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(redact(obj), indent=1, ensure_ascii=False), encoding="utf-8")


def captured_ids() -> list[str]:
    out = []
    for d in sorted(CAPTURES.iterdir()) if CAPTURES.exists() else []:
        rec = read_json(d / "capture.json")
        if rec and rec.get("status") == "ok":
            out.append(d.name)
    return out


def best_position(positions: list[str]) -> str:
    if not positions:
        return "absent"
    return min(positions, key=lambda p: POSITION_RANK[p])
