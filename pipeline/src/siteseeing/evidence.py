"""Validate a coder's label file and check every evidence item against the captured page.

Position (first screen / lower / one click / absent) is computed here from where the valid evidence
sits, never taken from the coder.
"""

from __future__ import annotations

import re

from .common import best_position, code_map, codebook, norm, read_json
from .paths import LABELS, capture_dir

REF_RE = re.compile(r"^([blis])(\d+)$")
# label files written before the scope screen existed: a missing `scope` means in scope
LEGACY_VERSIONS = {"0.1"}
# label files written before scope.excluded_as existed (the pilot coded under v0.2)
NO_EXCLUDED_AS = {"0.1", "0.2"}
# a quote may run across at most this many adjacent blocks
MAX_QUOTE_BLOCKS = 3


def load_index(site_id: str) -> dict:
    idx = read_json(capture_dir(site_id) / "index.json")
    if idx is None:
        raise FileNotFoundError(f"no index.json for {site_id}; run `siteseeing prepare` first")
    return prepare_index(idx)


def prepare_index(idx: dict) -> dict:
    """Add normalised block texts and the reading order (b1, b2, ...) used by the checks."""
    idx["_norm_blocks"] = {k: norm(v["text"]) for k, v in idx["blocks"].items()}
    order = sorted(idx["blocks"], key=lambda k: int(k[1:]))
    idx["_order"] = order
    idx["_next"] = dict(zip(order, order[1:]))
    idx["_prev"] = {b: a for a, b in idx["_next"].items()}
    return idx


def _spans(q: str, idx: dict, run: list[str]) -> bool:
    """True if quote q runs across the consecutive blocks in `run` (joined with or without a space)
    and is not wholly inside one of them. Callers try shorter runs first."""
    texts = [idx["_norm_blocks"][k] for k in run]
    if any(q in t for t in texts):
        return False
    return q in " ".join(texts) or q in "".join(texts)


def _runs_with(idx: dict, ref: str, n: int) -> list[list[str]]:
    """Every run of n consecutive blocks (reading order) that includes ref."""
    seq = [ref]
    while len(seq) < n and idx["_prev"].get(seq[0]):
        seq.insert(0, idx["_prev"][seq[0]])
    i_ref = len(seq) - 1
    while len(seq) < i_ref + n and idx["_next"].get(seq[-1]):
        seq.append(idx["_next"][seq[-1]])
    return [seq[i:i + n] for i in range(len(seq) - n + 1) if i <= i_ref < i + n]


def _span_at(q: str, idx: dict, ref: str) -> list[str] | None:
    """The shortest run of 2 to MAX_QUOTE_BLOCKS blocks, including ref, that the quote runs across."""
    for n in range(2, MAX_QUOTE_BLOCKS + 1):
        for run in _runs_with(idx, ref, n):
            if _spans(q, idx, run):
                return run
    return None


def _spans_anywhere(q: str, idx: dict) -> list[list[str]]:
    """Every shortest run, anywhere on the page, that the quote runs across."""
    order = idx["_order"]
    for n in range(2, MAX_QUOTE_BLOCKS + 1):
        runs = [order[i:i + n] for i in range(len(order) - n + 1) if _spans(q, idx, order[i:i + n])]
        if runs:
            return runs
    return []


def _texts_around(idx: dict, ref: str) -> list[str]:
    """A block's text, and its text joined to the block before and after it."""
    t = idx["_norm_blocks"].get(ref, "")
    out = [t]
    for a, b in ((idx["_prev"].get(ref), ref), (ref, idx["_next"].get(ref))):
        if a and b:
            ta, tb = idx["_norm_blocks"][a], idx["_norm_blocks"][b]
            out += [f"{ta} {tb}", ta + tb]
    return out


def _in_run(nv: str, idx: dict, ref: str, span: int = 8) -> bool:
    """True if nv, spaces ignored, sits in a run of up to `span` consecutive blocks that includes ref.
    Catches headlines set as one word per element, or rendered without spaces."""
    target = re.sub(r"\s+", "", nv)
    if not target:
        return False
    back = [ref]
    while len(back) < span and idx["_prev"].get(back[0]):
        back.insert(0, idx["_prev"][back[0]])
    run = back[:]
    while len(run) < len(back) + span - 1 and idx["_next"].get(run[-1]):
        run.append(idx["_next"][run[-1]])
    squashed = [re.sub(r"\s+", "", idx["_norm_blocks"][k]) for k in run]
    i_ref = len(back) - 1
    for i in range(0, i_ref + 1):
        for j in range(i_ref, min(i + span, len(run))):
            if target in "".join(squashed[i:j + 1]):
                return True
    return False


def _union(a: dict, b: dict) -> dict:
    x0, y0 = min(a["x"], b["x"]), min(a["y"], b["y"])
    x1, y1 = max(a["x"] + a["w"], b["x"] + b["w"]), max(a["y"] + a["h"], b["y"] + b["h"])
    return {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}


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
        if ref not in idx["blocks"]:
            return {**out, "valid": False, "problem": f"{ref} does not exist"}
        q = norm(item.get("quote"))
        if not q:
            return {**out, "valid": False, "problem": f"{ref} needs a quote"}
        span = None
        if q not in idx["_norm_blocks"][ref]:
            # the quote may sit in a different block (re-anchor to the highest one), or run across
            # up to MAX_QUOTE_BLOCKS adjacent blocks (b_i, b_i+1, ... in reading order)
            hits = sorted((k for k, t in idx["_norm_blocks"].items() if q in t),
                          key=lambda k: idx["blocks"][k]["box"]["y"])
            if hits:
                out["reanchored_from"] = ref
                ref = hits[0]
            else:
                span = _span_at(q, idx, ref)
                if span is None:
                    runs = _spans_anywhere(q, idx)
                    if not runs:
                        return {**out, "valid": False, "problem": f"quote not found in {ref} or anywhere on the page"}
                    runs.sort(key=lambda p: min(idx["blocks"][k]["box"]["y"] for k in p))
                    out["reanchored_from"] = ref
                    span = runs[0]
                ref = span[0]
                out["span"] = list(span)
            out["ref"] = ref
        blk = idx["blocks"][ref]
        box, nav = blk["box"], blk.get("nav_label")
        for k in (span or [])[1:]:
            nxt = idx["blocks"][k]
            box, nav = _union(box, nxt["box"]), nav and nxt.get("nav_label")
        if links_one_click and nav:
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


def excluded_as_values() -> list[str]:
    return [o["value"] for o in (codebook().get("scope") or {}).get("excluded_as", [])]


def check_scope(labels: dict, errors: list[str]) -> dict | None:
    """The coder's scope screen: {'in_scope': bool, 'reason': str, 'excluded_as': str | None}, plus
    'assumed' for old files."""
    scope = labels.get("scope")
    if scope is None:
        if labels.get("codebook_version") in LEGACY_VERSIONS:
            return {"in_scope": True, "reason": None, "assumed": True}
        errors.append('scope: missing; add "scope": {"in_scope": true or false, "reason": "<one sentence>"}')
        return None
    if not isinstance(scope, dict) or not isinstance(scope.get("in_scope"), bool):
        errors.append("scope: in_scope must be true or false")
        return None
    reason = scope.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        errors.append("scope: reason must be a sentence saying what kind of organisation this is")
        return None
    out = {"in_scope": scope["in_scope"], "reason": reason.strip(), "excluded_as": None}
    kind = scope.get("excluded_as")
    if scope["in_scope"]:
        if kind is not None:
            errors.append("scope: excluded_as is only for sites out of scope; remove it")
            return None
    elif kind is not None or labels.get("codebook_version") not in NO_EXCLUDED_AS:
        allowed = excluded_as_values()
        if kind not in allowed:
            errors.append(f"scope: excluded_as must be one of {', '.join(allowed)}")
            return None
        out["excluded_as"] = kind
    return out


def check_labels(labels: dict, site_id: str, idx: dict | None = None) -> dict:
    """Return {'errors': [...], 'warnings': [...], 'scope': {...}, 'codes': {code_id: checked}}.
    `idx` is the site's index.json (prepared); it is loaded from disk when not given."""
    idx = load_index(site_id) if idx is None else idx
    cmap = code_map()
    errors: list[str] = []
    warnings: list[str] = []
    checked: dict = {}

    if labels.get("site_id") != site_id:
        errors.append(f"site_id is {labels.get('site_id')!r}, expected {site_id!r}")
    if labels.get("codebook_version") != codebook()["version"]:
        warnings.append(f"codebook_version {labels.get('codebook_version')!r} != {codebook()['version']!r}")
    scope = check_scope(labels, errors)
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
                nv = norm(v)
                in_text = any(nv in t for it in valid if it["kind"] == "text" for t in _texts_around(idx, it["ref"]))
                if not in_text:
                    in_text = any(_in_run(nv, idx, it["ref"]) for it in valid if it["kind"] == "text")
                # text drawn inside the hero image: s0 with the text copied into value is enough
                from_s0 = any(it["kind"] == "segment" and it["ref"] == "s0" for it in valid)
                if from_s0 and not in_text:
                    same = [k for k, b in idx["blocks"].items()
                            if b["box"]["y"] < idx["first_screen_px"] and idx["_norm_blocks"][k] == nv]
                    if same:
                        warnings.append(f"{cid}: the value is the text of block {same[0]}; cite that block, not s0")
                elif not in_text:
                    warnings.append(f"{cid}: value is not a verbatim substring of the cited block")
        checked[cid] = res

    obs = labels.get("observations")
    if not isinstance(obs, list) or not obs:
        warnings.append("observations: add 3 to 6 short notes")
    return {"errors": errors, "warnings": warnings, "scope": scope, "codes": checked}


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
