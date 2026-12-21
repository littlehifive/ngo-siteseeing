"""Write the site's data: compressed screenshots and JSON (sites, codebook, summary, scorecard)."""

from __future__ import annotations

import statistics
from urllib.parse import urlparse

from PIL import Image

from .common import POSITIONS, captured_ids, code_map, codebook, read_json, write_json
from .paths import LABELS, SITE_DATA, SITE_SHOTS, capture_dir, raw_dir

Image.MAX_IMAGE_PIXELS = None
FULL_W = 960


def _shots(site_id: str) -> dict:
    src = raw_dir(site_id)
    out = SITE_SHOTS / site_id
    out.mkdir(parents=True, exist_ok=True)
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


def run() -> None:
    cmap = code_map()
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    sites = []
    for sid in captured_ids():
        final = read_json(LABELS / "final" / f"{sid}.json")
        rec = read_json(capture_dir(sid) / "capture.json")
        comp = read_json(capture_dir(sid) / "computed.json") or {}
        codes_out = {}
        for cid, f in (final or {"codes": {}})["codes"].items():
            c = {"status": f["status"]}
            for k in ("present", "position", "value", "label", "reason"):
                if k in f and f[k] is not None:
                    c[k] = f[k]
            c["evidence"] = _evidence(f.get("evidence", []))
            codes_out[cid] = c
        url = rec["final_url"]
        sites.append({
            "id": sid,
            "name": rec["name"],
            "url": url,
            "domain": (urlparse(url).hostname or "").removeprefix("www."),
            "coded": final is not None,
            "captured_at": rec["captured_at"],
            "page_height": rec["desktop"]["doc_height"],
            "shot_height": rec["desktop"].get("full_shot_height", rec["desktop"]["doc_height"]),
            "shots": _shots(sid),
            "computed": {k: comp.get(k) for k in (
                "screens", "words", "words_first_screen", "images", "videos", "menu_links", "footer_links",
                "donate_first_screen", "colors_first_screen", "colorfulness_first_screen",
                "lightness_first_screen", "complexity_kb_first_screen", "largest_font_first_screen")},
            "codes": codes_out,
        })
        print(f"exported {sid}")
    sites.sort(key=lambda s: s["name"].lower())
    write_json(SITE_DATA / "sites.json", sites)

    cb = codebook()
    write_json(SITE_DATA / "codebook.json", {
        "version": cb["version"],
        "first_screen_px": cb["first_screen_px"],
        "dimensions": cb["dimensions"],
        "codes": [{k: c[k] for k in ("id", "dimension", "label", "type", "question", "definition", "options", "links") if k in c}
                  for c in cb["codes"]],
    })

    coded = [s for s in sites if s["coded"]]
    summary: dict = {"n_sites": len(sites), "n_coded": len(coded), "codes": {}}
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
    print(f"\n{len(sites)} sites written to {SITE_DATA}")
