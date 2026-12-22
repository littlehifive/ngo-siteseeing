"""Checks for the codebook v0.2 pipeline rules: quotes across two adjacent blocks, the s0 headline,
and the scope screen (validator, finalize, export). No pytest needed:

    cd pipeline && uv run python tests/test_v02_rules.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from siteseeing.common import code_map  # noqa: E402
from siteseeing.evidence import check_item, check_labels, prepare_index  # noqa: E402
from siteseeing.export import set_aside_reason  # noqa: E402
from siteseeing.finalize import finalize_scope  # noqa: E402


def block(text: str, x: int, y: int, w: int, h: int, region: str = "main", nav: bool = False) -> dict:
    return {"text": text, "box": {"x": x, "y": y, "w": w, "h": h}, "region": region, "nav_label": nav,
            "link": None, "font_px": 16, "heading": None}


IDX = prepare_index({
    "site_id": "t",
    "first_screen_px": 900,
    "blocks": {
        "b1": block("Donate", 1300, 20, 80, 20, "nav", True),
        "b2": block("THE PERFECT GIFT", 80, 402, 575, 61),
        "b3": block("FOR SOMEONE WHO HAS EVERYTHING", 80, 462, 618, 121),
        "b4": block("Give a goat in their honor.", 80, 645, 614, 78),
        "b5": block("Hello", 80, 1200, 100, 20),
        "b6": block(", world", 180, 1200, 100, 20),
        "b7": block("Our mission is to end hunger", 80, 1500, 600, 20),
    },
    "links": {"l1": {"text": "Donate", "href": "/donate", "kind": "button", "region": "nav",
                     "box": {"x": 1300, "y": 20, "w": 80, "h": 20}, "internal": True}},
    "images": {},
    "segments": {"s0": {"id": "s0", "y0": 0, "y1": 900, "note": ""}, "s1": {"id": "s1", "y0": 900, "y1": 2700, "note": ""}},
})
PRESENCE = {"type": "presence", "links": "on_page"}
WHOLE = "The perfect gift for someone who has everything"


def test_cross_block_quotes() -> None:
    it = check_item({"ref": "b2", "quote": WHOLE}, IDX, PRESENCE)
    assert it["valid"] and it["ref"] == "b2" and it["span"] == ["b2", "b3"], it
    assert it["box"] == {"x": 80, "y": 402, "w": 618, "h": 181}, it["box"]
    assert it["position"] == "first_screen" and "reanchored_from" not in it

    it = check_item({"ref": "b3", "quote": WHOLE}, IDX, PRESENCE)  # cited where the quote ends
    assert it["valid"] and it["ref"] == "b2" and it["span"] == ["b2", "b3"], it

    it = check_item({"ref": "b7", "quote": WHOLE}, IDX, PRESENCE)  # cited the wrong block entirely
    assert it["valid"] and it["span"] == ["b2", "b3"] and it["reanchored_from"] == "b7", it

    assert check_item({"ref": "b3", "quote": "everything give a goat"}, IDX, PRESENCE)["span"] == ["b3", "b4"]
    assert check_item({"ref": "b5", "quote": "Hello, world"}, IDX, PRESENCE)["span"] == ["b5", "b6"]

    it = check_item({"ref": "b2", "quote": "perfect gift give a goat"}, IDX, PRESENCE)  # b2 and b4: not adjacent
    assert not it["valid"], it
    it = check_item({"ref": "b2", "quote": "everything everything"}, IDX, PRESENCE)
    assert not it["valid"], it

    # a quote wholly inside one block still re-anchors to that block, with no span (v0.1 behaviour)
    it = check_item({"ref": "b4", "quote": "perfect gift"}, IDX, PRESENCE)
    assert it["valid"] and it["ref"] == "b2" and "span" not in it and it["reanchored_from"] == "b4", it
    it = check_item({"ref": "b2", "quote": "perfect gift"}, IDX, PRESENCE)
    assert it["valid"] and it["ref"] == "b2" and "span" not in it and "reanchored_from" not in it, it


def labels(headline: dict, **top) -> dict:
    codes = {}
    for cid, c in code_map().items():
        if c["type"] == "presence":
            codes[cid] = {"present": False, "evidence": []}
        elif c["type"] == "category":
            codes[cid] = {"value": c["options"][0]["value"], "evidence": [{"ref": "s0", "note": "hero"}]}
        else:
            codes[cid] = {"value": None, "evidence": []}
    codes["headline"] = headline
    out = {"site_id": "t", "coder": "coder_a", "model": "m", "codebook_version": "0.2",
           "scope": {"in_scope": True, "reason": "A programme-delivery NGO."}, "codes": codes,
           "observations": ["a note"]}
    out.update(top)
    return out


def headline_result(headline: dict) -> tuple[dict, list[str]]:
    res = check_labels(labels(headline), "t", IDX)
    assert not res["errors"], res["errors"]
    return res["codes"]["headline"], [w for w in res["warnings"] if w.startswith("headline")]


def test_headline() -> None:
    whole = WHOLE.upper()
    r, w = headline_result({"value": whole, "evidence": [{"ref": "b2", "quote": whole}]})
    assert r["value_supported"] and not w, w
    r, w = headline_result({"value": whole, "evidence": [{"ref": "b2", "quote": "THE PERFECT GIFT"},
                                                         {"ref": "b3", "quote": "FOR SOMEONE WHO HAS EVERYTHING"}]})
    assert r["value_supported"] and not w, w

    # headline drawn into the hero image: s0 with the text copied into value, no warning
    r, w = headline_result({"value": "A Historic Moment for Girls' Education!",
                            "evidence": [{"ref": "s0", "note": "headline set in the hero image, left"}]})
    assert r["value_supported"] and not w, w
    # s0 still needs a note
    r, w = headline_result({"value": "A Historic Moment", "evidence": [{"ref": "s0"}]})
    assert r["value_supported"] is False and w, w
    # s0 cited although a first-screen block holds exactly this text: cite the block
    r, w = headline_result({"value": "Give a goat in their honor.", "evidence": [{"ref": "s0", "note": "hero"}]})
    assert len(w) == 1 and "cite that block" in w[0], w
    # a block citation whose text does not hold the value still warns
    r, w = headline_result({"value": "Something else", "evidence": [{"ref": "b2", "quote": "THE PERFECT GIFT"}]})
    assert len(w) == 1 and "verbatim" in w[0], w


def test_scope_validator() -> None:
    hl = {"value": None, "evidence": []}
    res = check_labels(labels(hl), "t", IDX)
    assert not res["errors"] and res["scope"] == {"in_scope": True, "reason": "A programme-delivery NGO.", "excluded_as": None}

    new = labels(hl)
    del new["scope"]
    res = check_labels(new, "t", IDX)
    assert any(e.startswith("scope: missing") for e in res["errors"]), res["errors"]

    old = labels(hl, codebook_version="0.1")
    del old["scope"]
    res = check_labels(old, "t", IDX)
    assert not res["errors"] and res["scope"] == {"in_scope": True, "reason": None, "assumed": True}, res

    for bad in ({"in_scope": "no", "reason": "x"}, {"in_scope": False}, {"in_scope": False, "reason": " "}, "out"):
        res = check_labels(labels(hl, scope=bad), "t", IDX)
        assert any(e.startswith("scope:") for e in res["errors"]), (bad, res["errors"])


def test_scope_finalize_and_export() -> None:
    def rec(status: str, a: bool, b: bool) -> dict:
        r = {"a_is": "coder_b", "b_is": "coder_a",
             "scope": {"status": status, "coder_a": {"in_scope": a, "reason": "ra"}, "coder_b": {"in_scope": b, "reason": "rb"}}}
        if status == "agreed":
            r["scope"]["in_scope"] = a
        return r

    assert finalize_scope(rec("agreed", False, False), {}, None)["in_scope"] is False
    assert finalize_scope({"a_is": "coder_a", "b_is": "coder_b"}, {}, None)["status"] == "assumed"
    d = {"in_scope": {"choice": "A", "reason": "grantmaker"}}
    f = finalize_scope(rec("dispute", True, False), d, d)  # A is coder_b, who said out of scope
    assert f["status"] == "refereed" and f["in_scope"] is False and f["winner"] == "coder_b", f
    f = finalize_scope(rec("dispute", True, False), d, {"in_scope": {"choice": "B", "reason": "ngo"}})
    assert f["status"] == "uncertain" and f["in_scope"] is True and f["split"] and f["note"], f
    f = finalize_scope(rec("dispute", True, False), {"in_scope": {"choice": "uncertain", "reason": "?"}}, None)
    assert f["status"] == "uncertain" and f["in_scope"] is True, f
    f = finalize_scope(rec("dispute", True, False), d, {})
    assert f["status"] == "pending" and f["in_scope"] is True, f

    out, keep = {"scope": {"in_scope": False}}, {"scope": {"in_scope": True}}
    en, non_en = {"words": 500, "likely_english": True}, {"words": 500, "likely_english": False}
    assert set_aside_reason(out, en) == "out_of_scope"
    assert set_aside_reason(out, non_en) == "not_english"
    assert set_aside_reason(keep, non_en) == "not_english"
    assert set_aside_reason(keep, en) is None
    assert set_aside_reason(None, en) is None
    # fewer than 60 words: an error page or placeholder, whatever the language or scope
    assert set_aside_reason(keep, {"words": 12, "likely_english": False}) == "unavailable"
    assert set_aside_reason(None, {}) == "unavailable"


def test_headline_split_across_many_blocks():
    from siteseeing.evidence import _in_run
    order = ["b1", "b2", "b3", "b4", "b5", "b6"]
    idx = {"_norm_blocks": dict(zip(order, ["menu", "social", "justice", "for", "all", "donate"]))}
    idx["_next"] = dict(zip(order, order[1:]))
    idx["_prev"] = {b: a for a, b in idx["_next"].items()}
    assert _in_run("social justice for all", idx, "b2")
    assert _in_run("social justice for all", idx, "b5")
    assert _in_run("socialjustice", idx, "b3")  # rendered without the space
    assert not _in_run("menu donate", idx, "b3")  # not consecutive


def test_duplicates():
    from siteseeing.export import duplicates
    recs = {
        "oxfam": {"source_url": "https://www.oxfam.org/en", "final_url": "https://www.oxfamamerica.org/?utm_source=oxfam.org"},
        "oxfamamerica": {"source_url": "https://oxfamamerica.org", "final_url": "https://www.oxfamamerica.org/"},
        "brac": {"source_url": "https://brac.net", "final_url": "https://www.brac.net/"},
        "a2": {"source_url": "https://x.org/b", "final_url": "https://y.org/"},
        "a1": {"source_url": "https://x.org/a", "final_url": "https://y.org"},
    }
    assert duplicates(recs) == {"oxfam": "oxfamamerica", "a2": "a1"}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok  {name}")
    print("all checks passed")
