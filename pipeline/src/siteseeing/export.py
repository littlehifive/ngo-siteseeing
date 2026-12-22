"""Write the site's data: compressed screenshots and JSON (sites, codebook, summary, scorecard)."""

from __future__ import annotations

import csv
import shutil
import zipfile
import statistics
from urllib.parse import urlparse

from PIL import Image

from . import design
from .common import POSITIONS, captured_ids, code_map, codebook, read_json, write_json
from .paths import CAPTURES, LABELS, ROOT, SITE, SITE_DATA, SITE_SHOTS, SOURCES, capture_dir, raw_dir

Image.MAX_IMAGE_PIXELS = None
FULL_W = 960


def _shots(site_id: str) -> dict:
    src = raw_dir(site_id)
    out = SITE_SHOTS / site_id
    out.mkdir(parents=True, exist_ok=True)
    done = out / "full.webp"
    if done.exists() and done.stat().st_mtime > (src / "desktop_full.png").stat().st_mtime:
        h = Image.open(done).height
        shots = {"thumb": f"shots/{site_id}/thumb.webp", "first": f"shots/{site_id}/first.webp",
                 "full": f"shots/{site_id}/full.webp", "full_h_px": h}
        if (out / "mobile.webp").exists():
            shots["mobile"] = f"shots/{site_id}/mobile.webp"
        return shots
    first = Image.open(src / "desktop_first.png").convert("RGB")
    first.resize((480, 300), Image.LANCZOS).save(out / "thumb.webp", quality=72, method=6)
    first.resize((1200, 750), Image.LANCZOS).save(out / "first.webp", quality=80, method=6)
    full = Image.open(src / "desktop_full.png").convert("RGB")
    h = round(full.height * FULL_W / full.width)
    full.resize((FULL_W, h), Image.LANCZOS).save(out / "full.webp", quality=70, method=6)
    shots = {"thumb": f"shots/{site_id}/thumb.webp", "first": f"shots/{site_id}/first.webp",
             "full": f"shots/{site_id}/full.webp", "full_h_px": h}
    mob = src / "mobile_first.png"
    if mob.exists():
        Image.open(mob).convert("RGB").resize((390, 844), Image.LANCZOS).save(out / "mobile.webp", quality=75, method=6)
        shots["mobile"] = f"shots/{site_id}/mobile.webp"
    return shots


ATLAS_W, ATLAS_H, ATLAS_COLS = 96, 60, 42  # 42 x 96 = 4032 px, under the common 4096 texture limit


def _atlas(ids: list[str]) -> None:
    """Every thumbnail, small, in one image: the wall loads one texture instead of a thousand."""
    rows = max(1, -(-len(ids) // ATLAS_COLS))
    sheet = Image.new("RGB", (ATLAS_COLS * ATLAS_W, rows * ATLAS_H), (128, 128, 128))
    for i, sid in enumerate(ids):
        im = Image.open(SITE_SHOTS / sid / "thumb.webp").convert("RGB").resize((ATLAS_W, ATLAS_H), Image.LANCZOS)
        sheet.paste(im, ((i % ATLAS_COLS) * ATLAS_W, (i // ATLAS_COLS) * ATLAS_H))
    sheet.save(SITE_SHOTS / "atlas.webp", quality=78, method=6)
    write_json(SITE_DATA / "atlas.json", {"src": "shots/atlas.webp", "cols": ATLAS_COLS, "w": ATLAS_W, "h": ATLAS_H,
                                          "width": sheet.width, "height": sheet.height,
                                          "index": {sid: i for i, sid in enumerate(ids)}})


SKILL = "ngo-homepage-design"


def skill_zip() -> None:
    """Zip the companion skill with its folder at the top level, as Claude's skill upload expects."""
    src = ROOT / "skill" / SKILL
    out = SITE / "public" / "skill" / f"{SKILL}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(src.rglob("*")):
            if f.is_file() and not f.name.startswith("."):
                info = zipfile.ZipInfo(f"{SKILL}/{f.relative_to(src).as_posix()}", date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes())


def _evidence(items: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for it in items:
        key = (it.get("ref"), it.get("quote"))
        if key in seen:
            continue
        seen.add(key)
        out.append({k: it[k] for k in ("ref", "quote", "note", "kind", "box", "position") if k in it})
    return out


MIN_WORDS = 60  # below this a "homepage" is an error page, placeholder, parked domain or blank render
# out-of-scope kinds that the method page counts apart, because they are not organisations in the frame
OWN_REASON = ("not_org_site", "inactive")


# Captures that failed in a way the automatic checks miss. mollyrosefoundation's first screen was
# recorded scrolled part way down the page, so its hero codes describe the wrong part of the page.
CAPTURE_FAULTS = {"mollyrosefoundation"}


def set_aside_reason(final: dict | None, comp: dict) -> str | None:
    """Why a captured site is left out of the site data, or None to keep it. Computed reasons
    (no real content, language) are checked before the coded scope decision."""
    if (comp.get("words") or 0) < MIN_WORDS:
        return "unavailable"
    if comp.get("likely_english") is False:
        return "not_english"
    scope = (final or {}).get("scope") or {}
    if scope.get("in_scope") is False:
        return scope["excluded_as"] if scope.get("excluded_as") in OWN_REASON else "out_of_scope"
    return None


def _page_key(url: str) -> tuple[str, str]:
    p = urlparse(url or "")
    return (p.hostname or "").removeprefix("www."), p.path.rstrip("/")


def duplicates(recs: dict[str, dict]) -> dict[str, str]:
    """Sites whose capture landed on the same page as another site's (a site that redirects some
    visitors to a sister organisation, say). Maps each dropped id to the id that is kept: the one
    whose own address is on the domain it landed on, else the first by id."""
    groups: dict[tuple[str, str], list[str]] = {}
    for sid, rec in recs.items():
        groups.setdefault(_page_key(rec.get("final_url", "")), []).append(sid)
    out: dict[str, str] = {}
    for (host, _), ids in groups.items():
        if len(ids) < 2:
            continue
        home = [s for s in sorted(ids) if _page_key(recs[s].get("source_url", ""))[0] == host]
        keep = (home or sorted(ids))[0]
        out.update({s: keep for s in ids if s != keep})
    return out


def _origin(rec: dict, notes: dict[str, dict[str, str]]) -> str:
    """Where a site came from: hand_picked (the anchor list) or the open list it was drawn from."""
    src = rec.get("source") or ""
    if src == "anchors":
        return "hand_picked"
    if src not in notes:
        path = SOURCES / f"{src}.csv"
        notes[src] = {}
        if path.exists():
            with path.open(newline="", encoding="utf-8") as fh:
                notes[src] = {r["id"]: r.get("group_note", "") for r in csv.DictReader(fh)}
    note = notes[src].get(rec["site_id"], "")
    return note.split(":")[0] or src or "other"


def run() -> None:
    cmap = code_map()
    notes: dict[str, dict[str, str]] = {}
    sample: dict[str, int] = {}
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    sites = []
    set_aside = {"robots": 0, "capture_failed": 0, "unavailable": 0, "duplicate": 0,
                 "not_english": 0, "out_of_scope": 0, "not_org_site": 0, "inactive": 0}
    out_of_scope_kinds: dict[str, int] = {}
    # Every site listed in a source that was captured from counts, including ones whose capture
    # timed out and left no record.
    statuses: dict[str, str] = {}
    sources_used: set[str] = set()
    for d in sorted(CAPTURES.iterdir()) if CAPTURES.exists() else []:
        rec = read_json(d / "capture.json")
        if rec:
            statuses[d.name] = rec.get("status", "error")
            sources_used.add(rec.get("source") or "")
    for src in sorted(sources_used):
        path = SOURCES / f"{src}.csv"
        if not path.exists():
            continue
        with path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                st = statuses.get(row["id"], "missing")
                if st == "robots_disallowed":
                    set_aside["robots"] += 1
                elif st != "ok":
                    set_aside["capture_failed"] += 1
    recs = {sid: read_json(capture_dir(sid) / "capture.json") for sid in captured_ids()}
    dupes = duplicates(recs)
    for sid, rec in recs.items():
        final = read_json(LABELS / "final" / f"{sid}.json")
        comp = read_json(capture_dir(sid) / "computed.json") or {}
        reason = set_aside_reason(final, comp)
        if not reason and sid in CAPTURE_FAULTS:
            reason = "capture_failed"
        if not reason and sid in dupes:
            reason = "duplicate"
            print(f"  {sid} landed on the same page as {dupes[sid]}")
        if reason == "out_of_scope":
            kind = final["scope"].get("excluded_as") or "unknown"
            out_of_scope_kinds[kind] = out_of_scope_kinds.get(kind, 0) + 1
        if reason:
            set_aside[reason] += 1
            shutil.rmtree(SITE_SHOTS / sid, ignore_errors=True)  # shots from an earlier export
            print(f"set aside {sid}: {reason}")
            continue
        codes_out = {}
        for cid, f in (final or {"codes": {}})["codes"].items():
            c = {"status": f["status"]}
            for k in ("present", "position", "value", "label", "reason"):
                if k in f and f[k] is not None:
                    c[k] = f[k]
            c["evidence"] = _evidence(f.get("evidence", []))
            codes_out[cid] = c
        origin = _origin(rec, notes)
        sample[origin] = sample.get(origin, 0) + 1
        url = rec["final_url"]
        sites.append({
            "id": sid,
            "name": rec["name"],
            "url": url,
            "domain": (urlparse(url).hostname or "").removeprefix("www."),
            "coded": final is not None,
            "origin": origin,
            "captured_at": rec["captured_at"],
            "page_height": rec["desktop"]["doc_height"],
            "shot_height": rec["desktop"].get("full_shot_height", rec["desktop"]["doc_height"]),
            "shots": _shots(sid),
            "computed": {k: comp.get(k) for k in (
                "screens", "words", "words_first_screen", "images", "videos", "menu_links", "footer_links",
                "donate_first_screen", "colors_first_screen", "colorfulness_first_screen",
                "lightness_first_screen", "complexity_kb_first_screen", "largest_font_first_screen")},
            "codes": codes_out,
            "design": design.build(rec, comp, codes_out),
        })
        print(f"exported {sid}")
    sites.sort(key=lambda s: s["name"].lower())
    write_json(SITE_DATA / "sites.json", sites)
    _atlas([s["id"] for s in sites])
    skill_zip()

    cb = codebook()
    write_json(SITE_DATA / "codebook.json", {
        "version": cb["version"],
        "first_screen_px": cb["first_screen_px"],
        "dimensions": cb["dimensions"],
        "excluded_as": [{k: o[k] for k in ("value", "label")} for o in (cb.get("scope") or {}).get("excluded_as", [])],
        "codes": [{k: c[k] for k in ("id", "dimension", "label", "type", "question", "definition", "options", "links") if k in c}
                  for c in cb["codes"]],
    })

    coded = [s for s in sites if s["coded"]]
    summary: dict = {"n_sites": len(sites), "n_coded": len(coded), "set_aside": set_aside,
                     "out_of_scope_kinds": out_of_scope_kinds, "sample": sample, "codes": {}}
    if sites:
        dates = sorted(s["captured_at"][:10] for s in sites)
        summary["captured_from"], summary["captured_to"] = dates[0], dates[-1]
        for k in ("screens", "words", "words_first_screen", "images", "menu_links"):
            vals = [s["computed"][k] for s in sites if s["computed"].get(k) is not None]
            summary[f"median_{k}"] = statistics.median(vals) if vals else None
    for cid, code in cmap.items():
        vals = [s["codes"][cid] for s in coded if cid in s["codes"]]
        if code["type"] == "presence":
            counts = {p: 0 for p in POSITIONS}
            counts["uncertain"] = 0
            for v in vals:
                if v["status"] in ("uncertain", "pending"):
                    counts["uncertain"] += 1
                else:
                    counts[v.get("position", "absent")] += 1
            summary["codes"][cid] = counts
        elif code["type"] == "category":
            counts = {o["value"]: 0 for o in code["options"]}
            counts["uncertain"] = 0
            for v in vals:
                if v["status"] in ("uncertain", "pending") or "value" not in v:
                    counts["uncertain"] += 1
                else:
                    counts[v["value"]] += 1
            summary["codes"][cid] = counts
        else:
            summary["codes"][cid] = {"with_value": sum(1 for v in vals if v.get("value"))}
    write_json(SITE_DATA / "summary.json", summary)
    sc = read_json(LABELS / "scorecard.json")
    if sc:
        write_json(SITE_DATA / "scorecard.json", sc)
    print(f"\n{len(sites)} sites written to {SITE_DATA}; set aside: "
          + ", ".join(f"{k} {v}" for k, v in set_aside.items()))
