"""Computed measures: everything countable, no model involved."""

from __future__ import annotations

import io
import re

import numpy as np
from PIL import Image

from .common import captured_ids, read_json, write_json
from .paths import FIRST_SCREEN_H, capture_dir, raw_dir

DONATE_RE = re.compile(r"\b(donate|donation|give( now| today| monthly)?|make a gift|support us|contribute)\b", re.I)
STOPWORDS = set(
    "the of and to a in is for that on with as are we our you your by this be it at from or an have"
    " their they more can will has all not who about its was which us help support".split()
)


def _colors(img: Image.Image, k: int = 6) -> list[dict]:
    small = img.convert("RGB").resize((360, 225))
    q = small.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: k * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    out = []
    for c, idx in counts:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        out.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "share": round(c / total, 3)})
    return out


def _colorfulness(img: Image.Image) -> float:
    a = np.asarray(img.convert("RGB").resize((480, 300)), dtype=np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    rg = r - g
    yb = 0.5 * (r + g) - b
    return float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))


def _lightness(img: Image.Image) -> float:
    a = np.asarray(img.convert("L").resize((480, 300)), dtype=np.float32)
    return float(a.mean() / 255)


def _jpeg_kb(img: Image.Image) -> float:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=75)
    return round(buf.tell() / 1024, 1)


def compute_site(site_id: str) -> dict:
    rec = read_json(capture_dir(site_id) / "capture.json")
    d = rec["desktop"]
    blocks, links, images = d["blocks"], d["links"], d["images"]
    fs = FIRST_SCREEN_H

    words_all = sum(len(b["text"].split()) for b in blocks)
    words_fs = sum(len(b["text"].split()) for b in blocks if b["box"]["y"] < fs)
    main_text = " ".join(b["text"] for b in blocks if b["region"] == "main")
    tokens = re.findall(r"[a-zA-Z']+", main_text.lower())
    english_share = round(sum(t in STOPWORDS for t in tokens) / max(len(tokens), 1), 3)

    imgs = [im for im in images if im["kind"] == "img"]
    videos = [im for im in images if im["kind"] == "video"]
    donate = [l for l in links if DONATE_RE.search(l["text"])]
    fs_blocks = [b for b in blocks if b["box"]["y"] < fs and b["region"] == "main"]

    first = Image.open(raw_dir(site_id) / "desktop_first.png")
    out = {
        "site_id": site_id,
        "page_height": d["doc_height"],
        "screens": round(d["doc_height"] / fs, 1),
        "words": words_all,
        "words_first_screen": words_fs,
        "text_blocks": len(blocks),
        "images": len(imgs),
        "images_first_screen": sum(1 for im in imgs if im["box"]["y"] < fs),
        "videos": len(videos),
        "video_first_screen": any(v["box"]["y"] < fs for v in videos),
        "links": sum(1 for l in links if l["kind"] == "link"),
        "menu_links": sum(1 for l in links if l["region"] in ("header", "nav") and l["kind"] == "link"),
        "footer_links": sum(1 for l in links if l["region"] == "footer" and l["kind"] == "link"),
        "external_links": sum(1 for l in links if l.get("internal") is False),
        "donate_links": len(donate),
        "donate_first_screen": any(l["box"]["y"] < fs for l in donate),
        "largest_font_first_screen": max((b["font_px"] for b in fs_blocks), default=0),
        "colors_first_screen": _colors(first),
        "colorfulness_first_screen": round(_colorfulness(first), 1),
        "lightness_first_screen": round(_lightness(first), 3),
        "complexity_kb_first_screen": _jpeg_kb(first),
        "html_lang": d.get("lang"),
        "english_stopword_share": english_share,
        "likely_english": (str(d.get("lang") or "").lower().startswith("en") or not d.get("lang")) and english_share >= 0.15,
        "generator": d.get("generator"),
        "cookie_banner_dismissed": bool((d.get("cookie_banner") or {}).get("clicked") or (d.get("cookie_banner") or {}).get("hidden_fixed")),
        "load_seconds": d.get("load_seconds"),
    }
    write_json(capture_dir(site_id) / "computed.json", out)
    return out


def run_all() -> None:
    for sid in captured_ids():
        c = compute_site(sid)
        print(sid, c["screens"], "screens", c["words"], "words", "english" if c["likely_english"] else "NOT ENGLISH?")
