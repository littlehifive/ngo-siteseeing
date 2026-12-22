"""Command-line entry point: `uv run siteseeing <command>`."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from .paths import SOURCES


def main() -> None:
    ap = argparse.ArgumentParser(prog="siteseeing")
    sub = ap.add_subparsers(dest="cmd", required=True)

    fr = sub.add_parser("frame", help="build the sampling frame from IATI and Wikidata (data/sources/frame.csv)")
    fr.add_argument("--refresh", action="store_true", help="refetch instead of using cached API responses")

    dr = sub.add_parser("draw", help="draw a seeded pilot sample from the frame (data/sources/pilot.csv)")
    dr.add_argument("--n", type=int, default=240)
    dr.add_argument("--seed", type=int, default=2026)
    dr.add_argument("--frame", type=Path, default=SOURCES / "frame.csv")
    dr.add_argument("--out", type=Path, default=SOURCES / "pilot.csv")
    dr.add_argument("--exclude", type=Path, nargs="*", default=[], help="source CSVs whose ids are not drawn again")

    c = sub.add_parser("capture", help="capture homepages listed in a source CSV")
    c.add_argument("--source", type=Path, default=SOURCES / "anchors.csv")
    c.add_argument("--only", nargs="*", help="site ids to capture")
    c.add_argument("--concurrency", type=int, default=4)
    c.add_argument("--force", action="store_true", help="re-capture sites already captured")

    sub.add_parser("compute", help="computed measures for every captured site")

    p = sub.add_parser("prepare", help="build coder packets (positioned text + screenshot segments)")
    p.add_argument("--only", nargs="*")

    v = sub.add_parser("validate", help="check one coder's label file (schema + evidence)")
    v.add_argument("--coder", required=True)
    v.add_argument("--site", required=True)

    sub.add_parser("reconcile", help="evidence check, agreement, and disputes for the referee")
    sub.add_parser("finalize", help="merge agreed and refereed labels; write the scorecard")
    sub.add_parser("export", help="write site data and compressed screenshots")
    sub.add_parser("status", help="show progress per site")
    sub.add_parser("redact", help="remove credentials from the committed data files in place")
    sc = sub.add_parser("scan", help="fail if committed or staged files contain credentials")
    sc.add_argument("--staged", action="store_true", help="only files staged for commit")

    args = ap.parse_args()
    if args.cmd == "frame":
        from .sources import build_frame

        build_frame(refresh=args.refresh)
    elif args.cmd == "draw":
        from .sources import draw

        draw(args.n, args.seed, args.frame, args.out, args.exclude)
    elif args.cmd == "capture":
        from .capture import run

        only = set(args.only) if args.only else None
        asyncio.run(run(args.source, only, args.concurrency, args.force))
    elif args.cmd == "compute":
        from .compute import run_all

        run_all()
    elif args.cmd == "prepare":
        from .prepare import run_all

        run_all(set(args.only) if args.only else None)
    elif args.cmd == "validate":
        from .evidence import validate_cli

        raise SystemExit(validate_cli(args.coder, args.site))
    elif args.cmd == "reconcile":
        from .reconcile import run

        run()
    elif args.cmd == "finalize":
        from .finalize import run

        run()
    elif args.cmd == "export":
        from .export import run

        run()
    elif args.cmd == "status":
        from .status import run

        run()
    elif args.cmd == "redact":
        from .redact_data import run

        run()
    elif args.cmd == "scan":
        import os

        from .paths import ROOT
        from .redact import main as scan_main

        os.chdir(ROOT)
        raise SystemExit(scan_main(["scan", "--staged"] if args.staged else ["scan"]))
