"""Progress table: one row per site in the capture directory."""

from __future__ import annotations

from .common import read_json
from .paths import CAPTURES, LABELS, raw_dir


def run() -> None:
    print(f"{'site':20} {'capture':18} packet  coder_a  coder_b  disputes  referee  final")
    for d in sorted(CAPTURES.iterdir()):
        rec = read_json(d / "capture.json") or {}
        sid = d.name
        packet = (d / "page.md").exists() and (raw_dir(sid) / "seg" / "s0.jpg").exists()
        row = [
            f"{sid:20}",
            f"{rec.get('status', '?'):18}",
            f"{'yes' if packet else '-':7}",
            f"{'yes' if (LABELS / 'coder_a' / f'{sid}.json').exists() else '-':8}",
            f"{'yes' if (LABELS / 'coder_b' / f'{sid}.json').exists() else '-':8}",
            f"{'yes' if (LABELS / 'disputes' / f'{sid}.json').exists() else '-':9}",
            f"{'yes' if (LABELS / 'referee' / f'{sid}.json').exists() else '-':8}",
            f"{'yes' if (LABELS / 'final' / f'{sid}.json').exists() else '-'}",
        ]
        print(" ".join(row))
