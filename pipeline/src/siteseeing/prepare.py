"""Build coder packets: page.md (positioned text with ids), index.json (for evidence checks), and
screenshot segments s0 (first screen) and s1..sN (rest of the page, top to bottom)."""

from __future__ import annotations

from urllib.parse import urlparse

from PIL import Image

from .common import captured_ids, read_json, write_json
from .paths import FIRST_SCREEN_H, capture_dir, raw_dir
from .redact import redact_text

SEG_H = 1800  # CSS px of page per segment after the first screen
MAX_SEGMENTS = 8  # after s0
S0_SIZE = (1200, 750)
SEG_SCALE = 0.5

Image.MAX_IMAGE_PIXELS = None


def _words(s: str) -> int:
    return len(s.split())


def _short_href(href: str | None, site_host: str) -> str:
    if not href:
        return ""
    try:
        u = urlparse(href)
    except ValueError:
        return href[:80]
    if u.scheme in ("mailto", "tel", "javascript"):
        return f"{u.scheme}:"
    host = (u.hostname or "").replace("www.", "")
    path = (u.path or "/") + (f"#{u.fragment}" if u.fragment and not u.path else "")
    if host == site_host or not host:
        return path[:80]
    return f"{host}{u.path if u.path != '/' else ''}"[:80]


def _segments(site_id: str, full_h: int) -> list[dict]:
    rd = raw_dir(site_id)
    seg_dir = rd / "seg"
    seg_dir.mkdir(exist_ok=True)
    for old in seg_dir.glob("s*.jpg"):
        old.unlink()
    segs = []
    first = Image.open(rd / "desktop_first.png").convert("RGB")
    first.resize(S0_SIZE, Image.LANCZOS).save(seg_dir / "s0.jpg", quality=82)
    segs.append({"id": "s0", "y0": 0, "y1": FIRST_SCREEN_H, "note": "first screen, before scrolling"})
    full = Image.open(rd / "desktop_full.png").convert("RGB")
    h = min(full.height, full_h)
    y = FIRST_SCREEN_H
    k = 1
    while y < h and k <= MAX_SEGMENTS:
        y1 = min(y + SEG_H, h)
        if y1 - y < 120:
            break
        crop = full.crop((0, y, full.width, y1))
        crop = crop.resize((int(crop.width * SEG_SCALE), int(crop.height * SEG_SCALE)), Image.LANCZOS)
        crop.save(seg_dir / f"s{k}.jpg", quality=80)
        segs.append({"id": f"s{k}", "y0": y, "y1": y1, "note": ""})
        y = y1
        k += 1
    if y < h:
        segs[-1]["note"] = f"page continues to y={h}; text below is listed in Blocks but not shown"
    return segs


def prepare_site(site_id: str) -> dict:
    rec = read_json(capture_dir(site_id) / "capture.json")
    d = rec["desktop"]
    host = (urlparse(rec["final_url"]).hostname or "").replace("www.", "")

    links = []
    for i, l in enumerate(d["links"]):
        links.append({"id": f"l{i + 1}", **l})
    blocks = []
    for i, b in enumerate(d["blocks"]):
        link_id = f"l{b['link'] + 1}" if b.get("link") is not None else None
        wc = _words(b["text"])
        nav_label = (link_id is not None and wc <= 8) or (b["region"] in ("header", "nav", "footer") and wc <= 6)
        blocks.append({"id": f"b{i + 1}", **b, "link": link_id, "nav_label": nav_label})
    images = []
    for i, im in enumerate(d["images"]):
        link_id = f"l{im['link'] + 1}" if im.get("link") is not None else None
        images.append({"id": f"i{i + 1}", **im, "link": link_id})

    segs = _segments(site_id, d.get("full_shot_height", d["doc_height"]))

    index = {
        "site_id": site_id,
        "first_screen_px": FIRST_SCREEN_H,
        "blocks": {b["id"]: {k: b[k] for k in ("text", "box", "region", "nav_label", "link", "font_px", "heading")} for b in blocks},
        "links": {l["id"]: {k: l[k] for k in ("text", "href", "kind", "region", "box", "internal")} for l in links},
        "images": {im["id"]: {k: im[k] for k in ("kind", "alt", "src", "region", "box", "link")} for im in images},
        "segments": {s["id"]: s for s in segs},
    }
    write_json(capture_dir(site_id) / "index.json", index)

    # ---- page.md for the coder
    out = []
    out.append(f"# {rec['name']}\n")
    out.append(f"- id: `{site_id}`")
    out.append(f"- url: {rec['final_url']}")
    out.append(f"- title: {d.get('title') or ''}")
    if d.get("description"):
        out.append(f"- meta description: {d['description']}")
    out.append(f"- html lang: {d.get('lang')}")
    out.append(f"- page height: {d['doc_height']} px (first screen is y < {FIRST_SCREEN_H})")
    out.append(f"- captured: {rec['captured_at']}")
    ck = d.get("cookie_banner") or {}
    if ck.get("clicked") or ck.get("hidden_fixed"):
        out.append("- a cookie notice or site chooser was dismissed before capture")
    if d.get("hidden_offscreen_blocks"):
        out.append(f"- {d['hidden_offscreen_blocks']} text blocks were off-screen horizontally (carousel slides not showing) and are omitted")
    if d.get("hidden_clipped"):
        out.append(f"- {d['hidden_clipped']} text blocks or links were inside collapsed panels or clipped containers (not visible without clicking) and are omitted")
    out.append("")
    out.append("## Segments (screenshots in data/raw/%s/seg/)\n" % site_id)
    for s in segs:
        out.append(f"- `{s['id']}` y {s['y0']} to {s['y1']}{' (' + s['note'] + ')' if s['note'] else ''}")
    out.append("")
    out.append("## Blocks\n")
    out.append("Format: id | y | font px, heading, region | text. `->lN` marks text that is a link label.\n")
    fs_done = False
    for b in blocks:
        if not fs_done and b["box"]["y"] >= FIRST_SCREEN_H:
            out.append(f"\n---- end of first screen (y = {FIRST_SCREEN_H}) in reading order; later blocks may still have small y ----\n")
            fs_done = True
        meta = f"{b['font_px']}px"
        if b["heading"]:
            meta += f" {b['heading']}"
        meta += f" {b['region']}"
        link = f" ->{b['link']}" if b["link"] else ""
        text = b["text"] if len(b["text"]) <= 700 else b["text"][:700] + " [...]"
        out.append(f"{b['id']} | y={b['box']['y']} | {meta}{link} | {text}")
    out.append("")
    out.append("## Links and buttons\n")
    out.append("Format: id | y | region, kind | label -> target\n")
    for region in ("header", "nav", "main", "footer"):
        rl = [l for l in links if l["region"] == region]
        if not rl:
            continue
        out.append(f"### {region}\n")
        for l in rl:
            tgt = _short_href(l["href"], host)
            out.append(f"{l['id']} | y={l['box']['y']} | {l['kind']} | {l['text'][:100]}{' -> ' + tgt if tgt else ''}")
        out.append("")
    out.append("## Images\n")
    out.append("Format: id | y | size | region, kind | alt text | file name\n")
    for im in images:
        b = im["box"]
        fname = im["src"].split("?")[0].rstrip("/").split("/")[-1][:60] if im["src"] else ""
        alt = im["alt"] or "(no alt)"
        link = f" ->{im['link']}" if im["link"] else ""
        out.append(f"{im['id']} | y={b['y']} | {b['w']}x{b['h']} | {im['region']} {im['kind']}{link} | {alt} | {fname}")
    (capture_dir(site_id) / "page.md").write_text(redact_text("\n".join(out) + "\n"), encoding="utf-8")
    return {"id": site_id, "blocks": len(blocks), "links": len(links), "images": len(images), "segments": len(segs)}


def run_all(only: set[str] | None = None) -> None:
    for sid in captured_ids():
        if only and sid not in only:
            continue
        print(prepare_site(sid))
