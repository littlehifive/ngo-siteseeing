"""Validate a coder's label file and check every evidence item against the captured page.

Position (first screen / lower / one click / absent) is computed here from where the valid evidence
sits, never taken from the coder.
"""

from __future__ import annotations

import re

from .common import best_position, code_map, codebook, norm, read_json
from .paths import LABELS, capture_dir

REF_RE = re.compile(r"^([blis])(\d+)$")


def load_index(site_id: str) -> dict:
    idx = read_json(capture_dir(site_id) / "index.json")
    if idx is None:
        raise FileNotFoundError(f"no index.json for {site_id}; run `siteseeing prepare` first")
    idx["_norm_blocks"] = {k: norm(v["text"]) for k, v in idx["blocks"].items()}
    return idx


def check_item(item: dict, idx: dict, code: dict) -> dict:
    """Return the item annotated with valid, problem, y, box, position, kind."""
    out = dict(item)
    ref = str(item.get("ref", "")).strip()
    m = REF_RE.match(ref)
    fs = idx["first_screen_px"]
    if not m:
        return {**out, "valid": False, "problem": f"bad ref {ref!r}"}
    kind = m.group(1)
    links_one_click = code.get("links") == "one_click"

    if kind == "b":
        blk = idx["blocks"].get(ref)
        if blk is None:
            return {**out, "valid": False, "problem": f"{ref} does not exist"}
        q = norm(item.get("quote"))
        if not q:
            return {**out, "valid": False, "problem": f"{ref} needs a quote"}
        if q not in idx["_norm_blocks"][ref]:
            # quote may sit in a different block: re-anchor when it is unique
            hits = [k for k, t in idx["_norm_blocks"].items() if q in t]
            if len(hits) == 1:
                out["reanchored_from"] = ref
                ref = hits[0]
                blk = idx["blocks"][ref]
                out["ref"] = ref
            elif len(hits) > 1:
                hits.sort(key=lambda k: idx["blocks"][k]["box"]["y"])
                out["reanchored_from"] = ref
                ref = hits[0]
                blk = idx["blocks"][ref]
                out["ref"] = ref
            else:
                return {**out, "valid": False, "problem": f"quote not found in {ref} or anywhere on the page"}
        box = blk["box"]
        if links_one_click and blk.get("nav_label"):
            pos = "one_click"
        else:
            pos = "first_screen" if box["y"] < fs else "lower"
        return {**out, "valid": True, "kind": "text", "y": box["y"], "box": box, "position": pos}

    if kind == "l":
        lk = idx["links"].get(ref)
        if lk is None:
            return {**out, "valid": False, "problem": f"{ref} does not exist"}
        q = norm(item.get("quote"))
        if q and q not in norm(lk["text"]):
            out["warning"] = f"quote does not match the label of {ref} ({lk['text'][:60]!r})"
        box = lk["box"]
        pos = "one_click" if links_one_click else ("first_screen" if box["y"] < fs else "lower")
        return {**out, "valid": True, "kind": "link", "y": box["y"], "box": box, "position": pos}

    if kind == "i":
        im = idx["images"].get(ref)
        if im is None:
            return {**out, "valid": False, "problem": f"{ref} does not exist"}
        if not str(item.get("note", "")).strip():
            return {**out, "valid": False, "problem": f"{ref} needs a note saying what the image shows"}
        box = im["box"]
        return {**out, "valid": True, "kind": "image", "y": box["y"], "box": box,
                "position": "first_screen" if box["y"] < fs else "lower"}

    seg = idx["segments"].get(ref)
    if seg is None:
        return {**out, "valid": False, "problem": f"{ref} does not exist"}
    if not str(item.get("note", "")).strip():
        return {**out, "valid": False, "problem": f"{ref} needs a note saying what is shown and where"}
    box = {"x": 0, "y": seg["y0"], "w": 1440, "h": seg["y1"] - seg["y0"]}
    return {**out, "valid": True, "kind": "segment", "y": seg["y0"], "box": box,
            "position": "first_screen" if seg["y0"] < fs else "lower"}


def check_labels(labels: dict, site_id: str) -> dict:
    """Return {'errors': [...], 'warnings': [...], 'codes': {code_id: checked}}."""
    idx = load_index(site_id)
    cmap = code_map()
    errors: list[str] = []
    warnings: list[str] = []
    checked: dict = {}

    if labels.get("site_id") != site_id:
        errors.append(f"site_id is {labels.get('site_id')!r}, expected {site_id!r}")
    if labels.get("codebook_version") != codebook()["version"]:
        warnings.append(f"codebook_version {labels.get('codebook_version')!r} != {codebook()['version']!r}")
    got = labels.get("codes") or {}
    for extra in sorted(set(got) - set(cmap)):
        errors.append(f"unknown code {extra!r}")

    for cid, code in cmap.items():
        ans = got.get(cid)
        if ans is None:
            errors.append(f"{cid}: missing")
            continue
        ev = ans.get("evidence")
        if not isinstance(ev, list):
            errors.append(f"{cid}: evidence must be a list")
            ev = []
        items = [check_item(e if isinstance(e, dict) else {"ref": e}, idx, code) for e in ev[:3]]
        if len(ev) > 3:
            warnings.append(f"{cid}: more than 3 evidence items; only the first 3 are checked")
        for it in items:
            if not it["valid"]:
                warnings.append(f"{cid}: evidence {it.get('ref')}: {it['problem']}")
            elif it.get("warning"):
                warnings.append(f"{cid}: evidence {it.get('ref')}: {it['warning']}")
        valid = [it for it in items if it["valid"]]
        res: dict = {"type": code["type"], "evidence": items}

        if code["type"] == "presence":
            p = ans.get("present")
            if not isinstance(p, bool):
                errors.append(f"{cid}: present must be true or false")
                continue
            if p and not valid:
                res["present"] = None  # unsupported
                res["position"] = None
                warnings.append(f"{cid}: present is true but no evidence survived the check")
            else:
                res["present"] = p
                res["position"] = best_position([it["position"] for it in valid]) if p else "absent"
            if code.get("value"):
                res["value"] = ans.get("value")
                if p and not ans.get("value"):
                    warnings.append(f"{cid}: present is true but value is empty")
        elif code["type"] == "category":
            v = ans.get("value")
            opts = [o["value"] for o in code["options"]]
            if v not in opts:
                errors.append(f"{cid}: value {v!r} is not one of {opts}")
                continue
            res["value"] = v
            if code.get("value"):
                res["label"] = ans.get("label")
            if not valid:
                warnings.append(f"{cid}: no valid evidence for the category")
        elif code["type"] == "text":
            v = ans.get("value")
            if v is not None and not isinstance(v, str):
                errors.append(f"{cid}: value must be a string or null")
                continue
            res["value"] = v
            if v and not valid:
                warnings.append(f"{cid}: value given but no valid evidence")
                res["value_supported"] = False
            elif v:
                res["value_supported"] = True
                if not any(norm(v) in idx["_norm_blocks"].get(it["ref"], "") for it in valid if it["kind"] == "text"):
                    warnings.append(f"{cid}: value is not a verbatim substring of the cited block")
        checked[cid] = res

    obs = labels.get("observations")
    if not isinstance(obs, list) or not obs:
        warnings.append("observations: add 3 to 6 short notes")
    return {"errors": errors, "warnings": warnings, "codes": checked}


def validate_cli(coder: str, site_id: str) -> int:
    path = LABELS / coder / f"{site_id}.json"
    labels = read_json(path)
    if labels is None:
        print(f"ERROR: {path} not found")
        return 2
    res = check_labels(labels, site_id)
    for e in res["errors"]:
        print(f"ERROR: {e}")
    for w in res["warnings"]:
        print(f"WARNING: {w}")
    if res["errors"]:
        print(f"FAILED: {len(res['errors'])} errors, {len(res['warnings'])} warnings")
        return 1
    print(f"OK ({len(res['warnings'])} warnings)")
    return 0
