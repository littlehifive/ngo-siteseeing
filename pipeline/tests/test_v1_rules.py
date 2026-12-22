"""Checks for the codebook v1.0 pipeline rules: quotes across three adjacent blocks, and
scope.excluded_as through the validator, finalize and export.

    cd pipeline && uv run pytest -q
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from siteseeing.evidence import check_item, check_labels  # noqa: E402
from siteseeing.export import set_aside_reason  # noqa: E402
from siteseeing.finalize import finalize_scope  # noqa: E402
from test_v02_rules import IDX, PRESENCE, labels  # noqa: E402

HL = {"value": None, "evidence": []}
EN = {"words": 500, "likely_english": True}


def test_three_block_quotes() -> None:
    q = "the perfect gift for someone who has everything give a goat"
    for ref in ("b2", "b3", "b4"):
        it = check_item({"ref": ref, "quote": q}, IDX, PRESENCE)
        assert it["valid"] and it["ref"] == "b2" and it["span"] == ["b2", "b3", "b4"], (ref, it)
    assert it["box"] == {"x": 80, "y": 402, "w": 618, "h": 321}, it["box"]
    # found elsewhere on the page when the cited block is wrong
    it = check_item({"ref": "b7", "quote": q}, IDX, PRESENCE)
    assert it["valid"] and it["span"] == ["b2", "b3", "b4"] and it["reanchored_from"] == "b7", it
    # a two-block quote still reports the shorter run
    assert check_item({"ref": "b4", "quote": "everything give a goat"}, IDX, PRESENCE)["span"] == ["b3", "b4"]
    # four blocks is too many
    it = check_item({"ref": "b2", "quote": "the perfect gift for someone who has everything give a goat in their honor. hello"}, IDX, PRESENCE)
    assert not it["valid"], it


def v1(scope: dict) -> dict:
    return labels(HL, codebook_version="1.0", scope=scope)


def test_excluded_as_validator() -> None:
    res = check_labels(v1({"in_scope": False, "reason": "A grantmaker.", "excluded_as": "foundation"}), "t", IDX)
    assert not res["errors"] and res["scope"]["excluded_as"] == "foundation", res
    # required under v1.0 when out of scope, and must be a listed value
    for bad in ({"in_scope": False, "reason": "A grantmaker."},
                {"in_scope": False, "reason": "A grantmaker.", "excluded_as": "funder"},
                {"in_scope": True, "reason": "An NGO.", "excluded_as": "foundation"}):
        res = check_labels(v1(bad), "t", IDX)
        assert any(e.startswith("scope: excluded_as") for e in res["errors"]), (bad, res["errors"])
    # pilot (v0.2) files have no excluded_as and stay valid
    res = check_labels(labels(HL, scope={"in_scope": False, "reason": "A grantmaker."}), "t", IDX)
    assert not res["errors"] and res["scope"]["excluded_as"] is None, res


def test_excluded_as_finalize_and_export() -> None:
    def rec(status: str, a: dict, b: dict) -> dict:
        r = {"a_is": "coder_b", "b_is": "coder_a",
             "scope": {"status": status, "coder_a": {"reason": "ra", **a}, "coder_b": {"reason": "rb", **b}}}
        if status == "agreed":
            r["scope"]["in_scope"] = a["in_scope"]
        return r

    lapsed = {"in_scope": False, "excluded_as": "not_org_site"}
    f = finalize_scope(rec("agreed", lapsed, lapsed), {}, None)
    assert f["in_scope"] is False and f["excluded_as"] == "not_org_site", f
    assert set_aside_reason({"scope": f}, EN) == "not_org_site"

    # the coders agree it is out but name different kinds: out of scope, kind unknown
    f = finalize_scope(rec("agreed", lapsed, {"in_scope": False, "excluded_as": "membership"}), {}, None)
    assert f["in_scope"] is False and "excluded_as" not in f, f
    assert set_aside_reason({"scope": f}, EN) == "out_of_scope"

    # a refereed scope dispute takes the winner's kind (A is coder_b here)
    d = {"in_scope": {"choice": "A", "reason": "archive of a closed charity"}}
    f = finalize_scope(rec("dispute", {"in_scope": True}, {"in_scope": False, "excluded_as": "inactive"}), d, d)
    assert f["status"] == "refereed" and f["excluded_as"] == "inactive", f
    assert set_aside_reason({"scope": f}, EN) == "inactive"

    f = finalize_scope(rec("agreed", {"in_scope": False, "excluded_as": "foundation"},
                           {"in_scope": False, "excluded_as": "foundation"}), {}, None)
    assert set_aside_reason({"scope": f}, EN) == "out_of_scope"
    assert "excluded_as" not in finalize_scope(rec("agreed", {"in_scope": True}, {"in_scope": True}), {}, None)
