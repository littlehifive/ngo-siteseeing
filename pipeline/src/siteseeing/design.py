"""A homepage's design profile: the visual traits a designer would borrow, measured from the desktop
capture (styles the browser computed) and placed against the coded content.

The profile never carries the organisation's words, logo or photos. It carries colours, type sizes,
shapes, the hero's arrangement and the order of sections, so a page with other content can borrow them.
"""

from __future__ import annotations

import colorsys
import re
from collections import Counter

FIRST = 900  # first screen, desktop CSS px
PAGE_W = 1440

SERIF = {
    "georgia", "times", "times new roman", "garamond", "eb garamond", "playfair display", "merriweather",
    "lora", "pt serif", "libre baskerville", "crimson text", "crimson pro", "source serif pro",
    "source serif 4", "noto serif", "cormorant", "cormorant garamond", "baskerville", "bitter",
    "roboto slab", "zilla slab", "arvo", "domine", "spectral", "cardo", "alegreya", "dm serif display",
    "dm serif text", "frank ruhl libre", "libre caslon text", "newsreader", "fraunces", "tiempos",
    "tiempos headline", "freight text pro", "freight display pro", "abril fatface", "prata", "gelasio",
    "noticia text", "old standard tt", "vollkorn", "cambria", "rockwell", "museo slab", "adobe garamond pro",
    "minion pro", "caslon", "big caslon", "didot", "bodoni", "ibm plex serif", "literata", "petrona",
    "recoleta", "canela", "chronicle display", "publico", "lyon", "gt sectra", "ogg", "serif",
}
MONO = {"courier", "courier new", "roboto mono", "ibm plex mono", "space mono", "jetbrains mono",
        "source code pro", "fira mono", "fira code", "dm mono", "monospace", "menlo", "consolas"}
DISPLAY = {"bebas neue", "oswald", "anton", "league gothic", "barlow condensed", "fjalla one",
           "archivo black", "alfa slab one", "teko", "big shoulders display", "druk", "knockout",
           "passion one", "staatliches", "titan one", "bungee", "righteous", "pacifico", "lobster",
           "permanent marker", "caveat", "shadows into light", "amatic sc", "dancing script"}
SERIF_HINTS = ("slab", "garamond", "oldstyle", "old style", "antiqua", "caslon", "bodoni", "didot", "sabon",
               "palatino", "georgia", "times", "minion", "freight", "tiempos", "publico", "lyon", "chronicle",
               "mercury", "baskerville", "playfair", "merriweather", "lora")
GENERIC = {"sans-serif", "system-ui", "-apple-system", "blinkmacsystemfont", "ui-sans-serif", "arial",
           "helvetica", "helvetica neue", "segoe ui", "inherit", "initial"}

# Codes whose evidence marks what a section holds, with the plain name used in the profile.
ROLE = {
    "mission_statement": "mission statement",
    "says_what": "what we do",
    "says_where": "where we work",
    "claim_reach": "people reached figure",
    "claim_places": "places figure",
    "claim_money": "money figure",
    "claim_org_people": "staff or supporter figure",
    "outcome_claim": "outcome claim",
    "ev_story": "personal story",
    "ev_activity_numbers": "activity numbers",
    "ev_outcome_numbers": "outcome numbers",
    "ev_external": "external evidence",
    "partner_logos": "partner logos",
    "ratings_awards": "ratings or awards",
    "press": "press mentions",
    "endorsement": "endorsement quote",
    "beneficiary_voice": "quote from someone served",
    "donate_ask": "donation ask",
    "ask_action": "action ask",
    "ask_volunteer": "volunteer ask",
    "ask_newsletter": "newsletter sign-up",
    "leadership": "leadership",
    "annual_report": "annual report",
    "financials": "financial information",
}


# ---------------------------------------------------------------- colour helpers

def parse_rgb(s: str | None) -> tuple[int, int, int, float] | None:
    if not s or not isinstance(s, str):
        return None
    m = re.match(r"rgba?\(([^)]+)\)", s.strip())
    if not m:
        return None
    parts = [p.strip() for p in m.group(1).replace("/", ",").split(",") if p.strip()]
    try:
        r, g, b = (int(float(p)) for p in parts[:3])
        a = float(parts[3]) if len(parts) > 3 else 1.0
    except (ValueError, IndexError):
        return None
    return r, g, b, a


def to_hex(c: tuple) -> str:
    return "#{:02x}{:02x}{:02x}".format(*[max(0, min(255, int(v))) for v in c[:3]])


def luminance(c: tuple) -> float:
    def ch(v: float) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def saturation(c: tuple) -> float:
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c[:3]))
    return s if 0.08 < l < 0.92 else 0.0


def contrast(a: tuple, b: tuple) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _near(a: tuple, b: tuple, tol: int = 18) -> bool:
    return all(abs(x - y) <= tol for x, y in zip(a[:3], b[:3]))


def font_category(name: str | None) -> str:
    if not name:
        return "unknown"
    n = name.strip().strip("'\"").lower()
    if n in SERIF or ("serif" in n and "sans" not in n) or any(k in n for k in SERIF_HINTS):
        return "serif"
    if n in MONO or "mono" in n:
        return "mono"
    if n in DISPLAY or "condensed" in n or "gothic" in n and "sans" not in n:
        return "display"
    return "sans"


def _clean_font(name: str | None) -> str | None:
    if not name:
        return None
    n = name.strip().strip("'\"")
    return None if n.lower() in GENERIC else n


def _px(v) -> float | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.match(r"(-?[\d.]+)px", str(v))
    if m:
        return float(m.group(1))
    if str(v).strip().endswith("%"):
        return 999.0  # percentage radius: treat as pill/circle
    return None


# ---------------------------------------------------------------- profile

def _visible(b: dict) -> bool:
    bx = b.get("box") or {}
    return bx.get("y", -1) >= 0 and bx.get("w", 0) > 0 and bx.get("x", -1) > -50 and bx.get("x", 0) < PAGE_W


def _weighted_mode(items: list[tuple[object, float]]):
    c: Counter = Counter()
    for k, w in items:
        if k is not None:
            c[k] += w
    return c.most_common(1)[0][0] if c else None


def _band_kind(fill: str, bg: tuple) -> str:
    if fill in ("image", "gradient"):
        return fill
    c = parse_rgb(fill)
    if not c:
        return "plain"
    if luminance(c) < 0.18:
        return "dark"
    if saturation(c) > 0.35 and luminance(c) < 0.75:
        return "colour"
    if _near(c, bg, 6):
        return "plain"
    return "tint"


def build(rec: dict, comp: dict, codes: dict | None) -> dict | None:
    """Design profile for one captured site, or None when the capture has no style data (an older
    capture made before styles were recorded)."""
    d = rec.get("desktop") or {}
    design = d.get("design")
    if not design:
        return None
    blocks = [b for b in d.get("blocks", []) if _visible(b)]
    links = [l for l in d.get("links", []) if _visible(l)]
    images = [i for i in d.get("images", []) if _visible(i)]
    height = d.get("doc_height") or 0

    bg = parse_rgb(design.get("page_bg"))
    if not bg or bg[3] < 0.5:
        bg = (255, 255, 255, 1.0)
    sections = [s for s in design.get("sections", []) if s.get("y1", 0) > s.get("y0", 0)]
    page_bg = bg
    fills: Counter = Counter()
    for s in sections:
        c = parse_rgb(s["fill"])
        if c:
            fills[to_hex(c)] += s["y1"] - s["y0"]
    if fills and height:
        top, h = fills.most_common(1)[0]
        covered = sum(s["y1"] - s["y0"] for s in sections)
        if h >= 0.35 * height or (covered < 0.5 * height and h >= 0.2 * height and luminance(page_bg) < 0.2):
            bg = parse_rgb(f"rgb({int(top[1:3], 16)},{int(top[3:5], 16)},{int(top[5:7], 16)})")

    def fill_at(y: float) -> tuple | None:
        best = None
        for s in sections:
            if s["y0"] <= y < s["y1"]:
                best = s  # innermost/latest wins, as recorded
        if not best:
            return bg
        return parse_rgb(best["fill"]) if best["fill"] not in ("image", "gradient") else None

    # ---- type
    main = [b for b in blocks if b.get("region") not in ("header", "nav", "footer") and not b.get("link_text")]
    first = [b for b in blocks if b["box"]["y"] < FIRST and b.get("region") not in ("nav", "footer")
             and not b.get("link_text") and len((b.get("text") or "").split()) >= 2]
    hero_block = max(first or main or [None], key=lambda b: (b or {}).get("font_px", 0) or 0)
    body_items = [b for b in main if len((b.get("text") or "").split()) >= 12 and (b.get("font_px") or 0) <= 24]
    body_px = _weighted_mode([(b.get("font_px"), len(b["text"])) for b in body_items]) or 16
    body_color = _weighted_mode([(to_hex(c), len(b["text"])) for b in body_items
                                 if (c := parse_rgb(b.get("color")))])
    hero_px = (hero_block or {}).get("font_px") or comp.get("largest_font_first_screen") or body_px
    heads = [b for b in main if b.get("heading") in ("h2", "h3") and (b.get("font_px") or 0) > body_px and b is not hero_block]
    if not heads:
        heads = [b for b in main if body_px * 1.3 <= (b.get("font_px") or 0) < hero_px and b is not hero_block]
    sizes = sorted(b["font_px"] for b in heads)
    section_px = sizes[len(sizes) // 2] if sizes else None
    head_font = _clean_font((hero_block or {}).get("font_family")) or _clean_font(
        _weighted_mode([(b.get("font_family"), 1) for b in heads]))
    body_font = _clean_font(design.get("body_font")) or _clean_font(
        _weighted_mode([(b.get("font_family"), len(b["text"])) for b in body_items]))
    heading_color = _weighted_mode([(to_hex(c), len(b["text"])) for b in (heads or ([hero_block] if hero_block else []))
                                    if b and (c := parse_rgb(b.get("color"))) and contrast(c, bg) >= 3]) or body_color
    ls = _px((hero_block or {}).get("letter_spacing"))
    tracking = "normal"
    if ls is not None and hero_px:
        em = ls / hero_px
        tracking = "tight" if em <= -0.01 else "wide" if em >= 0.04 else "normal"
    hero_case = "uppercase" if (hero_block or {}).get("transform") == "uppercase" else "as written"
    head_upper = sum(1 for b in heads if b.get("transform") == "uppercase")

    # ---- buttons: filled or outlined links in the first two screens that look like buttons
    btns = []
    for l in links:
        st = l.get("style") or {}
        bx = l["box"]
        if not st or bx["y"] > FIRST * 2 or not (50 <= bx["w"] <= 420 and 26 <= bx["h"] <= 90):
            continue
        fill = parse_rgb(st.get("bg"))
        filled = bool(fill and fill[3] >= 0.6)
        behind = fill_at(bx["y"] + bx["h"] / 2)
        if filled and behind and _near(fill, behind, 10):
            filled = False
        outlined = bool(st.get("border")) and not filled
        if not (filled or outlined):
            continue
        r = _px(st.get("radius")) or 0.0
        btns.append({"l": l, "fill": fill if filled else None, "outlined": outlined, "radius": r,
                     "h": bx["h"], "area": bx["w"] * bx["h"], "upper": st.get("transform") == "uppercase",
                     "weight": st.get("weight"), "color": parse_rgb(st.get("color"))})
    btn = None
    if btns:
        filled_btns = [b for b in btns if b["fill"]]
        pool = filled_btns or btns
        btn = max(pool, key=lambda b: (saturation(b["fill"]) if b["fill"] else 0) * 2 + b["area"] / 20000)
    shape = None
    radius_px = None
    if btns:
        rs = [b["radius"] / max(b["h"], 1) for b in btns]
        med = sorted(rs)[len(rs) // 2]
        shape = "pill" if med >= 0.45 else "rounded" if med >= 0.08 else "square"
        radius_px = int(round(sorted(b["radius"] for b in btns)[len(btns) // 2]))
        radius_px = min(radius_px, 999)

    # ---- accent colour: main button fill, else the most saturated link or heading colour, else a swatch
    accent = None
    accent_text = None
    if btn and btn["fill"] and saturation(btn["fill"]) > 0.15:
        accent, accent_text = btn["fill"], btn["color"]
    if not accent:
        cands = [(c, saturation(c)) for l in links if l.get("region") == "main"
                 and (c := parse_rgb((l.get("style") or {}).get("color"))) and saturation(c) > 0.3]
        cands += [(c, saturation(c)) for b in heads if (c := parse_rgb(b.get("color"))) and saturation(c) > 0.3]
        if cands:
            accent = max(cands, key=lambda x: x[1])[0]
    if not accent:
        sw = [(parse_rgb(f"rgb({int(s['hex'][1:3],16)},{int(s['hex'][3:5],16)},{int(s['hex'][5:7],16)})"), s["share"])
              for s in comp.get("colors_first_screen") or []]
        sw = [(c, w) for c, w in sw if c and saturation(c) > 0.3]
        if sw:
            accent = max(sw, key=lambda x: saturation(x[0]) * x[1])[0]
    if accent and not accent_text:
        accent_text = (255, 255, 255, 1) if contrast(accent, (255, 255, 255)) >= contrast(accent, (17, 17, 17)) else (17, 17, 17, 1)

    # ---- section bands
    bands = []
    for s in sections:
        kind = _band_kind(s["fill"], bg)
        if bands and bands[-1]["kind"] == kind and kind in ("plain",) and s["y0"] <= bands[-1]["y1"] + 40:
            bands[-1]["y1"] = max(bands[-1]["y1"], s["y1"])
            continue
        fill = s["fill"] if s["fill"] in ("image", "gradient") else (to_hex(parse_rgb(s["fill"])) if parse_rgb(s["fill"]) else None)
        bands.append({"y0": s["y0"], "y1": s["y1"], "kind": kind, "fill": fill})
    # fill gaps with plain bands so the page reads top to bottom
    filled: list[dict] = []
    y = 0
    for b in sorted(bands, key=lambda b: b["y0"]):
        if b["y0"] > y + 120:
            filled.append({"y0": y, "y1": b["y0"], "kind": _band_kind(to_hex(page_bg) and f"rgb{page_bg[:3]}", bg), "fill": to_hex(page_bg)})
        if b["y1"] <= y:
            continue
        b = dict(b, y0=max(b["y0"], y))
        filled.append(b)
        y = b["y1"]
    if height and height > y + 160:
        filled.append({"y0": y, "y1": height, "kind": _band_kind(f"rgb{page_bg[:3]}", bg), "fill": to_hex(page_bg)})
    # merge neighbours of the same kind, then cap the count
    merged: list[dict] = []
    for b in filled:
        if merged and merged[-1]["kind"] == b["kind"] and merged[-1]["fill"] == b["fill"]:
            merged[-1]["y1"] = b["y1"]
        else:
            merged.append(dict(b))
    merged = [b for b in merged if b["y1"] - b["y0"] >= 100] or merged
    while len(merged) > 14:
        i = min(range(len(merged)), key=lambda i: merged[i]["y1"] - merged[i]["y0"])
        j = i - 1 if i > 0 else i + 1
        a, b = sorted((i, j))
        merged[a]["y1"] = merged[b]["y1"]
        del merged[b]

    # what each band holds, from the coded evidence
    holds: list[list[str]] = [[] for _ in merged]
    for cid, role in ROLE.items():
        r = (codes or {}).get(cid) or {}
        if r.get("status") in ("uncertain", "pending") or r.get("position") not in ("first_screen", "lower"):
            continue
        ys = [e["box"]["y"] for e in r.get("evidence", []) if e.get("box") and e.get("kind") != "segment"]
        if not ys:
            continue
        yv = min(ys)
        for i, b in enumerate(merged):
            if b["y0"] <= yv < b["y1"]:
                if role not in holds[i]:
                    holds[i].append(role)
                break
    foot_ys = [bl["box"]["y"] for bl in d.get("blocks", []) if bl.get("region") == "footer" and _visible(bl)]
    foot_y = min(foot_ys) if foot_ys else None
    out_sections = []
    for i, (b, h) in enumerate(zip(merged, holds)):
        role = "section"
        if i == 0 and b["y1"] - b["y0"] <= 240:
            role = "header"
        elif b["y0"] <= FIRST / 2 < b["y1"]:
            role = "hero"
        elif foot_y is not None and b["y0"] - 40 <= foot_y < b["y1"] and i == len(merged) - 1:
            role = "footer"
        out_sections.append({"role": role, "kind": b["kind"], "fill": b["fill"], "height": int(b["y1"] - b["y0"]), "holds": h})

    def code_val(cid: str) -> str | None:
        r = (codes or {}).get(cid) or {}
        return None if r.get("status") in ("uncertain", "pending") else r.get("value")

    # ---- hero
    hero_band = next((s for s in merged if s["y0"] <= FIRST / 2 < s["y1"]), None)
    big_img = max((i for i in images if i["box"]["y"] < FIRST and i["box"]["w"] >= 300),
                  key=lambda i: i["box"]["w"] * i["box"]["h"], default=None)
    layout = "text only"
    align = "left"
    if hero_block:
        cx = hero_block["box"]["x"] + hero_block["box"]["w"] / 2
        align = "centred" if abs(cx - PAGE_W / 2) < 140 and hero_block["box"]["x"] > 200 else "left" if cx < PAGE_W / 2 else "right"
    if hero_band and hero_band["kind"] == "image" or big_img and big_img["box"]["w"] >= PAGE_W * 0.7:
        layout = "text over full-width image"
    elif big_img:
        img_cx = big_img["box"]["x"] + big_img["box"]["w"] / 2
        text_cx = (hero_block["box"]["x"] + hero_block["box"]["w"] / 2) if hero_block else PAGE_W / 2
        layout = "split, image right" if img_cx > text_cx else "split, image left"
    elif hero_band and hero_band["kind"] in ("dark", "colour", "gradient"):
        layout = "text on colour band"
    if layout == "text only" and code_val("hero_media") in ("photo", "video", "carousel"):
        layout = "text over full-width image" if code_val("hero_media") != "video" else "text over full-width video"
    headline = ((codes or {}).get("headline") or {}).get("value") or ""

    # ---- images
    big = [i for i in images if i["box"]["w"] >= 160 and i["box"]["h"] >= 100]
    img_r = [(_px(i.get("radius")) or 0) for i in big]
    img_shape = None
    if img_r:
        med = sorted(img_r)[len(img_r) // 2]
        img_shape = "square corners" if med < 3 else "rounded" if med < 200 else "circle"

    header = design.get("header") or {}
    words = comp.get("words") or 0
    screens = comp.get("screens") or 1
    theme = "dark" if luminance(bg) < 0.2 else "light"
    dark_bands = sum(1 for s in out_sections if s["kind"] == "dark")
    surface = _weighted_mode([(s["fill"], s["height"]) for s in out_sections if s["kind"] in ("tint", "colour")])

    return {
        "theme": theme,
        "palette": {
            "background": to_hex(bg),
            "surface": surface,
            "text": body_color,
            "heading": heading_color,
            "accent": to_hex(accent) if accent else None,
            "accent_text": to_hex(accent_text) if accent_text else None,
            "swatches": [s["hex"] for s in (comp.get("colors_first_screen") or [])][:6],
            "dark_bands": dark_bands,
        },
        "type": {
            "heading_font": head_font,
            "heading_style": font_category(head_font),
            "body_font": body_font,
            "body_style": font_category(body_font),
            "hero_px": int(hero_px) if hero_px else None,
            "section_px": int(section_px) if section_px else None,
            "body_px": int(body_px) if body_px else None,
            "heading_weight": (hero_block or {}).get("font_weight"),
            "hero_case": hero_case,
            "section_case": "uppercase" if heads and head_upper / len(heads) > 0.5 else "as written",
            "tracking": tracking,
        },
        "buttons": {
            "shape": shape,
            "radius_px": radius_px,
            "style": ("filled" if btn and btn["fill"] else "outlined") if btn else None,
            "case": ("uppercase" if sum(b["upper"] for b in btns) > len(btns) / 2 else "as written") if btns else None,
            "weight": btn["weight"] if btn else None,
        },
        "header": {
            "position": header.get("position"),
            "height": header.get("height"),
            "menu_links": comp.get("menu_links"),
        },
        "hero": {
            "layout": layout,
            "align": align,
            "fill": hero_band["kind"] if hero_band else None,
            "height": int(hero_band["y1"] - hero_band["y0"]) if hero_band and hero_band["y1"] - hero_band["y0"] <= FIRST * 1.4 else None,
            "media": code_val("hero_media"),
            "subject": code_val("hero_subject"),
            "leads_with": code_val("lead_frame"),
            "cta": code_val("primary_cta"),
            "headline_words": len(headline.split()) if headline else None,
        },
        "images": {"count": comp.get("images"), "corners": img_shape},
        "length_screens": screens,
        "words_per_screen": int(round(words / max(screens, 1))),
        "sections": out_sections,
    }
