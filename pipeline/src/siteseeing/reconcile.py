"""Compare the two blind coders, code by code, after the evidence check.

Writes data/labels/reconciled/<id>.json (agreements and the A/B mapping, kept from the referee) and
data/labels/disputes/<id>.json (what the referee sees: answers as A and B, evidence already checked).
"""

from __future__ import annotations

import difflib
import hashlib

from .common import best_position, captured_ids, code_map, norm, read_json, write_json
from .evidence import check_labels
from .paths import LABELS

CODERS = ("coder_a", "coder_b")
SCOPE_QUESTION = ("Is this site in the study population: the homepage of a donor-funded programme-delivery "
                  "or advocacy organisation? See the Scope section of pipeline/codebook/coder_instructions.md.")


def _similar(a: str | None, b: str | None) -> bool:
    a, b = norm(a), norm(b)
    if not a and not b:
        return True
    if not a or not b:
        return False
    return a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def _answer_for_referee(code: dict, res: dict) -> dict:
    out: dict = {}
    if code["type"] == "presence":
        out["present"] = res.get("present")
        if res.get("present") is None:
            out["note"] = "said present, but none of its evidence was found on the page"
        if code.get("value"):
            out["value"] = res.get("value")
    else:
        out["value"] = res.get("value")
    out["evidence"] = [
        {k: v for k, v in it.items() if k in ("ref", "span", "quote", "note", "valid", "problem", "y", "position")}
        for it in res.get("evidence", [])
    ]
    return out


def _scope_for_referee(scope: dict) -> dict:
    out = {"in_scope": scope["in_scope"], "reason": scope.get("reason")}
    if scope.get("excluded_as"):
        out["excluded_as"] = scope["excluded_as"]
    if scope.get("assumed"):
        out["note"] = "coded before the scope screen existed; counted as in scope"
    return out


def _scope_entry(checked: dict) -> dict:
    s1, s2 = checked["coder_a"]["scope"], checked["coder_b"]["scope"]
    entry: dict = {"coder_a": s1, "coder_b": s2}
    if s1["in_scope"] == s2["in_scope"]:
        entry.update(status="agreed", in_scope=s1["in_scope"])
    else:
        entry["status"] = "dispute"
    return entry


def _flip(site_id: str) -> bool:
    """Deterministic per-site A/B assignment, so the referee cannot learn which coder is A."""
    return int(hashlib.sha256(site_id.encode()).hexdigest(), 16) % 2 == 1


def reconcile_site(site_id: str) -> dict | None:
    labels = {c: read_json(LABELS / c / f"{site_id}.json") for c in CODERS}
    if any(v is None for v in labels.values()):
        return None
    checked = {c: check_labels(labels[c], site_id) for c in CODERS}
    for c in CODERS:
        if checked[c]["errors"]:
            raise ValueError(f"{c}/{site_id} has schema errors: {checked[c]['errors'][:3]}")
    a_is, b_is = ("coder_b", "coder_a") if _flip(site_id) else ("coder_a", "coder_b")

    cmap = code_map()
    scope = _scope_entry(checked)
    rec: dict = {"site_id": site_id, "a_is": a_is, "b_is": b_is, "scope": scope, "codes": {}}
    disputes: dict = {}
    if scope["status"] == "dispute":
        disputes["in_scope"] = {
            "question": SCOPE_QUESTION,
            "A": _scope_for_referee(checked[a_is]["scope"]),
            "B": _scope_for_referee(checked[b_is]["scope"]),
        }
    for cid, code in cmap.items():
        r1, r2 = checked["coder_a"]["codes"].get(cid), checked["coder_b"]["codes"].get(cid)
        entry: dict = {"coder_a": r1, "coder_b": r2}
        if code["type"] == "presence":
            p1, p2 = r1.get("present"), r2.get("present")
            if p1 is None and p2 is None:
                entry["status"] = "uncertain"
                entry["reason"] = "both coders' evidence failed the check"
            elif p1 is not None and p1 == p2:
                entry["status"] = "agreed"
                entry["present"] = p1
                valid = [it for r in (r1, r2) for it in r["evidence"] if it["valid"]] if p1 else []
                entry["position"] = best_position([it["position"] for it in valid]) if p1 else "absent"
                if code.get("value") and p1:
                    entry["value"] = r1.get("value") or r2.get("value")
            else:
                entry["status"] = "dispute"
        elif code["type"] == "category":
            if r1["value"] == r2["value"]:
                entry["status"] = "agreed"
                entry["value"] = r1["value"]
                if code.get("value"):
                    entry["label"] = r1.get("label") or r2.get("label")
            else:
                entry["status"] = "dispute"
        else:  # text
            if _similar(r1.get("value"), r2.get("value")):
                entry["status"] = "agreed"
                pick = r1 if r1.get("value_supported") else r2
                entry["value"] = pick.get("value")
            else:
                entry["status"] = "dispute"
        rec["codes"][cid] = entry
        if entry["status"] == "dispute":
            disputes[cid] = {
                "question": code["question"],
                "A": _answer_for_referee(code, checked[a_is]["codes"][cid]),
                "B": _answer_for_referee(code, checked[b_is]["codes"][cid]),
            }
    rec["observations"] = {c: labels[c].get("observations", []) for c in CODERS}
    rec["models"] = {c: labels[c].get("model") for c in CODERS}
    write_json(LABELS / "reconciled" / f"{site_id}.json", rec)
    dpath = LABELS / "disputes" / f"{site_id}.json"
    if disputes:
        write_json(dpath, {"site_id": site_id, "disputes": disputes})
    elif dpath.exists():
        dpath.unlink()
    return rec


def run() -> None:
    cmap = code_map()
    stats = {cid: {"n": 0, "agreed": 0, "dispute": 0, "uncertain": 0} for cid in cmap}
    scope_stats = {"agreed_in": 0, "agreed_out": 0, "dispute": 0, "assumed": 0}
    n_sites = 0
    for sid in captured_ids():
        rec = reconcile_site(sid)
        if rec is None:
            continue
        n_sites += 1
        sc = rec["scope"]
        nd = sc["status"] == "dispute"
        if nd:
            scope_stats["dispute"] += 1
        else:
            scope_stats["agreed_in" if sc["in_scope"] else "agreed_out"] += 1
        scope_stats["assumed"] += all(sc[c].get("assumed") for c in CODERS)
        for cid, e in rec["codes"].items():
            stats[cid]["n"] += 1
            stats[cid][e["status"]] += 1
            nd += e["status"] == "dispute"
        print(f"{sid}: {nd} disputes{' (including scope)' if sc['status'] == 'dispute' else ''}")
    print(f"\n{n_sites} sites reconciled")
    print(f"scope: {scope_stats['agreed_in']} agreed in scope ({scope_stats['assumed']} assumed from old files), "
          f"{scope_stats['agreed_out']} agreed out of scope, {scope_stats['dispute']} disputes\n")
    print(f"{'code':22} agree  disputes  uncertain")
    for cid, s in stats.items():
        if s["n"]:
            print(f"{cid:22} {s['agreed'] / s['n']:5.0%}  {s['dispute']:8}  {s['uncertain']:9}")
