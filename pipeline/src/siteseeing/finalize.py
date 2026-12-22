"""Merge agreements and referee decisions into final labels, and compute the scorecard."""

from __future__ import annotations

from .common import best_position, captured_ids, code_map, codebook, read_json, write_json
from .paths import LABELS

AGREEMENT_BAR = 0.8


def _valid(res: dict) -> list[dict]:
    keep = ("ref", "span", "quote", "note", "kind", "box", "position")
    return [{k: it[k] for k in keep if k in it} for it in res.get("evidence", []) if it.get("valid")]


def _kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa = sum(a for a, _ in pairs) / n
    pb = sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    if pe >= 1:
        return None  # both coders gave the same answer everywhere: kappa undefined
    return round((po - pe) / (1 - pe), 3)


SPLIT_REASON = "The coders disagreed, and so did the two referees."
SCOPE_KEPT = "scope uncertain; counted as in scope"


def _excluded_as(s: dict, coders: tuple[str, ...]) -> dict:
    """The kind of out-of-scope site, when the coders whose answer stands name the same one."""
    kinds = {s[c].get("excluded_as") for c in coders}
    kind = kinds.pop() if len(kinds) == 1 else None
    return {"excluded_as": kind} if kind else {}


def finalize_scope(rec: dict, decisions: dict, check_decisions: dict | None) -> dict:
    """Final in_scope for a site. Anything short of a settled "out of scope" counts as in scope."""
    s = rec.get("scope")
    if s is None or (s["status"] == "agreed" and all(s[c].get("assumed") for c in ("coder_a", "coder_b"))):
        return {"in_scope": True, "status": "assumed", "note": "coded before the scope screen; counted as in scope"}
    reasons = {c: s[c]["reason"] for c in ("coder_a", "coder_b") if s[c].get("reason")}
    if s["status"] == "agreed":
        kind = {} if s["in_scope"] else _excluded_as(s, ("coder_a", "coder_b"))
        return {"in_scope": s["in_scope"], "status": "agreed", "reasons": reasons, **kind}
    d = decisions.get("in_scope")
    c = check_decisions.get("in_scope") if check_decisions is not None else None
    if d is None or (check_decisions is not None and c is None):
        return {"in_scope": True, "status": "pending", "reasons": reasons, "note": "awaiting the referees; counted as in scope"}
    choice = d.get("choice")
    out: dict = {"reasons": reasons, "referees": {"referee": choice}}
    if c is not None:
        out["referees"]["check"] = c.get("choice")
        if c.get("choice") != choice:
            return {**out, "in_scope": True, "status": "uncertain", "split": True, "reason": SPLIT_REASON, "note": SCOPE_KEPT}
    if choice not in ("A", "B"):
        return {**out, "in_scope": True, "status": "uncertain", "reason": d.get("reason"), "note": SCOPE_KEPT}
    winner = rec["a_is"] if choice == "A" else rec["b_is"]
    kind = {} if s[winner]["in_scope"] else _excluded_as(s, (winner,))
    return {**out, "in_scope": s[winner]["in_scope"], "status": "refereed", "winner": winner, "reason": d.get("reason"), **kind}


def finalize_site(rec: dict, referee: dict | None, check: dict | None = None) -> dict:
    """Merge one site. `referee` and `check` are the two referees' files (different models). When
    the check file exists, a dispute is settled only if both referees chose the same answer."""
    cmap = code_map()
    decisions = (referee or {}).get("decisions", {})
    check_decisions = (check or {}).get("decisions", {}) if check else None
    out: dict = {"site_id": rec["site_id"], "scope": finalize_scope(rec, decisions, check_decisions), "codes": {}}
    for cid, e in rec["codes"].items():
        code = cmap[cid]
        r1, r2 = e["coder_a"], e["coder_b"]
        f: dict = {"status": e["status"]}
        if e["status"] == "agreed":
            if code["type"] == "presence":
                f["present"] = e["present"]
                f["position"] = e["position"]
                if code.get("value"):
                    f["value"] = e.get("value")
                f["evidence"] = (_valid(r1) + _valid(r2)) if e["present"] else []
            else:
                f["value"] = e.get("value")
                if "label" in e:
                    f["label"] = e["label"]
                f["evidence"] = _valid(r1) + _valid(r2)
        elif e["status"] == "uncertain":
            f.update({"present": None, "position": None, "evidence": [], "reason": e.get("reason")})
        else:  # dispute
            d = decisions.get(cid)
            c = check_decisions.get(cid) if check_decisions is not None else None
            if d is None or (check_decisions is not None and c is None):
                f["status"] = "pending"
                out["codes"][cid] = f
                continue
            f["reason"] = d.get("reason")
            choice = d.get("choice")
            if c is not None:
                f["referees"] = {"referee": choice, "check": c.get("choice")}
                if c.get("choice") != choice:
                    f.update({"status": "uncertain", "present": None, "position": None, "evidence": [], "value": None,
                              "reason": SPLIT_REASON, "split": True})
                    out["codes"][cid] = f
                    continue
            if choice not in ("A", "B"):
                f.update({"status": "uncertain", "present": None, "position": None, "evidence": [], "value": None})
                out["codes"][cid] = f
                continue
            winner_coder = rec["a_is"] if choice == "A" else rec["b_is"]
            w = e[winner_coder]
            f["status"] = "refereed"
            f["winner"] = winner_coder
            if code["type"] == "presence":
                if w.get("present") is None:
                    f.update({"status": "uncertain", "present": None, "position": None, "evidence": []})
                else:
                    ev = _valid(w)
                    f["present"] = w["present"]
                    f["position"] = best_position([x["position"] for x in ev]) if w["present"] else "absent"
                    f["evidence"] = ev if w["present"] else []
                    if code.get("value"):
                        f["value"] = w.get("value")
            else:
                f["value"] = w.get("value")
                if code.get("value"):
                    f["label"] = w.get("label")
                f["evidence"] = _valid(w)
        out["codes"][cid] = f
    out["observations"] = rec.get("observations", {})
    out["models"] = rec.get("models", {})
    return out


def run() -> None:
    cmap = code_map()
    sc = {
        cid: {"n": 0, "agreed": 0, "disputes": 0, "uncertain_pre": 0, "referee_a": 0, "referee_b": 0,
              "referee_uncertain": 0, "final_uncertain": 0, "pending": 0, "invalid_evidence": 0, "pairs": [],
              "referee_split": 0}
        for cid in cmap
    }
    models: dict = {}
    lean = {r: {"coder_a": 0, "coder_b": 0, "uncertain": 0} for r in ("referee", "check")}
    scope = {"out_of_scope": 0, "agreed": 0, "refereed": 0, "uncertain": 0, "pending": 0, "assumed": 0}
    n_sites = 0
    for sid in captured_ids():
        rec = read_json(LABELS / "reconciled" / f"{sid}.json")
        if rec is None:
            continue
        referee = read_json(LABELS / "referee" / f"{sid}.json")
        check = read_json(LABELS / "referee_check" / f"{sid}.json")
        final = finalize_site(rec, referee, check)
        final["referee_model"] = (referee or {}).get("model")
        final["referee_check_model"] = (check or {}).get("model")
        write_json(LABELS / "final" / f"{sid}.json", final)
        n_sites += 1
        scope[final["scope"]["status"]] += 1
        scope["out_of_scope"] += final["scope"]["in_scope"] is False
        models.update({k: v for k, v in rec.get("models", {}).items() if v})
        if referee and referee.get("model"):
            models["referee"] = referee["model"]
        if check and check.get("model"):
            models["referee_check"] = check["model"]
        for cid, e in rec["codes"].items():
            s = sc[cid]
            s["n"] += 1
            s["agreed"] += e["status"] == "agreed"
            s["disputes"] += e["status"] == "dispute"
            s["uncertain_pre"] += e["status"] == "uncertain"
            s["invalid_evidence"] += sum(
                not it.get("valid") for c in ("coder_a", "coder_b") for it in (e[c] or {}).get("evidence", [])
            )
            fs = final["codes"][cid]["status"]
            s["referee_split"] += bool(final["codes"][cid].get("split"))
            for r, ch in (final["codes"][cid].get("referees") or {}).items():
                lean[r][{"A": rec["a_is"], "B": rec["b_is"]}.get(ch, "uncertain")] += 1
            s["final_uncertain"] += fs == "uncertain"
            s["pending"] += fs == "pending"
            if e["status"] == "dispute" and fs in ("refereed", "uncertain"):
                w = final["codes"][cid].get("winner")
                if w == "coder_a":
                    s["referee_a"] += 1
                elif w == "coder_b":
                    s["referee_b"] += 1
                else:
                    s["referee_uncertain"] += 1
            if cmap[cid]["type"] == "presence":
                p1, p2 = e["coder_a"].get("present"), e["coder_b"].get("present")
                if isinstance(p1, bool) and isinstance(p2, bool):
                    s["pairs"].append((p1, p2))

    rows = []
    for cid, s in sc.items():
        if not s["n"]:
            continue
        agreement = s["agreed"] / s["n"]
        rows.append({
            "code": cid,
            "type": cmap[cid]["type"],
            "n": s["n"],
            "agreement": round(agreement, 3),
            "kappa": _kappa(s["pairs"]) if cmap[cid]["type"] == "presence" else None,
            "disputes": s["disputes"],
            "referee_sided_with": {"coder_a": s["referee_a"], "coder_b": s["referee_b"], "uncertain": s["referee_uncertain"]},
            "referees_split": s["referee_split"],
            "uncertain": s["final_uncertain"],
            "uncertain_share": round(s["final_uncertain"] / s["n"], 3),
            "pending": s["pending"],
            "invalid_evidence_items": s["invalid_evidence"],
            "weak": agreement < AGREEMENT_BAR,
        })
    scorecard = {
        "codebook_version": codebook()["version"],
        "sites": n_sites,
        "agreement_bar": AGREEMENT_BAR,
        "models": models,
        "mean_agreement": round(sum(r["agreement"] for r in rows) / max(len(rows), 1), 3),
        # how each referee decided across all disputes, mapped back to coders (unblinded here)
        "referee_lean": {"referee": lean["referee"], "referee_check": lean["check"]},
        "referees_agreed": sum(r["disputes"] for r in rows) - sum(r["referees_split"] for r in rows),
        "disputes": sum(r["disputes"] for r in rows),
        # the scope screen: how the final in_scope was reached, and how many sites are out
        "scope": scope,
        "codes": rows,
    }
    write_json(LABELS / "scorecard.json", scorecard)
    print(f"{n_sites} sites finalized; mean agreement {scorecard['mean_agreement']:.0%}")
    print("scope: " + ", ".join(f"{k} {v}" for k, v in scope.items()))
    print(f"{'code':22} agree  kappa  disputes  ref a/b/unc  split  uncertain  pending")
    for r in rows:
        k = f"{r['kappa']:.2f}" if r["kappa"] is not None else "  -  "
        rs = r["referee_sided_with"]
        flag = "  WEAK" if r["weak"] else ""
        print(f"{r['code']:22} {r['agreement']:5.0%}  {k:>5}  {r['disputes']:8}  {rs['coder_a']:>3}/{rs['coder_b']}/{rs['uncertain']:<5}  {r['referees_split']:5}  {r['uncertain']:9}  {r['pending']:7}{flag}")
    tot = {k: sum(r["referee_sided_with"][k] for r in rows) for k in ("coder_a", "coder_b", "uncertain")}
    print(f"\nsettled disputes went to coder_a {tot['coder_a']}, coder_b {tot['coder_b']}; "
          f"{sum(r['referees_split'] for r in rows)} split between referees")
