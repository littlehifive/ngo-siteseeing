"""Keep credentials out of the committed data.

Homepages sometimes carry credentials in their own markup: map keys in tile addresses, signed image
and video links, share tokens, meeting passcodes. The capture records every link and image address,
so without this step those values would be republished in the repository. `redact` replaces each
value with REDACTED and keeps the rest of the address, so links, positions and evidence still work.
`scan` reports any credential-shaped string left in files about to be committed.

Self-contained (standard library only) so the git hook and CI can run it without the package:
    python3 pipeline/src/siteseeing/redact.py scan [--staged] [paths...]
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REDACTED = "REDACTED"

# Query, fragment or matrix parameters whose values are credentials.
_PARAM = re.compile(
    r"([?&#;](?:key|api_key|apikey|api-key|access_token|accesstoken|token|auth|auth_token|client_secret|"
    r"secret|signature|sig|password|pwd|passcode)=)([^&#\s\"'<>\\]{8,})",
    re.IGNORECASE,
)
# user:password@ in a URL.
_BASIC_AUTH = re.compile(r"(https?://[^/\s:@\"'<>]+:)([^/\s@\"'<>]+)(@)")

# Credential formats recognisable on their own, wherever they appear.
PATTERNS: dict[str, re.Pattern[str]] = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "Google OAuth client secret": re.compile(r"GOCSPX-[0-9A-Za-z_\-]{20,}"),
    "Mapbox token": re.compile(r"\b[ps]k\.eyJ[0-9A-Za-z_\-]{10,}\.[0-9A-Za-z_\-]{10,}"),
    "AWS access key id": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "Stripe key": re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{16,}"),
    "Slack token": re.compile(r"\bxox[abprs]-[0-9A-Za-z\-]{10,}"),
    "Slack webhook": re.compile(r"hooks\.slack\.com/services/T[0-9A-Z]+/B[0-9A-Z]+/[0-9A-Za-z]+"),
    "GitHub token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[0-9A-Za-z]{30,}|\bgithub_pat_[0-9A-Za-z_]{40,}"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "SendGrid key": re.compile(r"\bSG\.[0-9A-Za-z_\-]{16,}\.[0-9A-Za-z_\-]{16,}"),
    "Mailchimp key": re.compile(r"\b[0-9a-f]{32}-us[0-9]{1,2}\b"),
    "OpenAI or Anthropic key": re.compile(r"(?<![\w/\-])sk-(?:proj-|ant-)?[0-9A-Za-z_\-]{20,}"),
    "Shopify token": re.compile(r"\bshp(?:at|ss|ca|pa)_[0-9a-fA-F]{32}"),
    "Telegram bot token": re.compile(r"\b[0-9]{8,10}:AA[0-9A-Za-z_\-]{33}\b"),
    "Facebook token": re.compile(r"\bEAA[A-Za-z0-9]{30,}"),
    "JSON web token": re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
}
_NAMED = [("credential in a link parameter", _PARAM), ("password in a link", _BASIC_AUTH)]


def redact_text(s: str) -> str:
    if not s:
        return s
    s = _PARAM.sub(lambda m: m.group(1) + REDACTED, s)
    s = _BASIC_AUTH.sub(lambda m: m.group(1) + REDACTED + m.group(3), s)
    for rx in PATTERNS.values():
        s = rx.sub(REDACTED, s)
    return s


def redact(obj):
    """A copy of a JSON-like object with every string redacted (keys included)."""
    if isinstance(obj, str):
        return redact_text(obj)
    if isinstance(obj, dict):
        return {redact_text(k) if isinstance(k, str) else k: redact(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(v) for v in obj]
    return obj


def find(text: str) -> list[str]:
    """Names of the credential kinds found in a line of text."""
    out = [name for name, rx in _NAMED if any(m.group(2) != REDACTED for m in rx.finditer(text))]
    out += [name for name, rx in PATTERNS.items() if rx.search(text)]
    return out


_BINARY = (".webp", ".png", ".jpg", ".jpeg", ".gif", ".zip", ".woff", ".woff2", ".ico", ".pdf")


def _git(*args: str) -> list[str]:
    res = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return [line for line in res.stdout.split("\n") if line]


def _staged_text(path: str) -> str:
    res = subprocess.run(["git", "show", f":{path}"], capture_output=True, check=False)
    return res.stdout.decode("utf-8", errors="ignore")


def scan(paths: list[str], staged: bool = False) -> list[tuple[str, int, str]]:
    """(file, line, kind) for every credential-shaped string. Staged mode reads the copy in the index."""
    hits = []
    for p in paths:
        if p.endswith(_BINARY):
            continue
        if staged:
            text = _staged_text(p)
        elif Path(p).is_file():
            text = Path(p).read_text(encoding="utf-8", errors="ignore")
        else:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for name in find(line):
                hits.append((p, i, name))
    return hits


def main(argv: list[str]) -> int:
    if not argv or argv[0] != "scan":
        print(__doc__)
        return 2
    args = argv[1:]
    if "--staged" in args:
        paths = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR")
    elif [a for a in args if not a.startswith("-")]:
        paths = [a for a in args if not a.startswith("-")]
    else:
        paths = _git("ls-files", "--cached", "--others", "--exclude-standard")
    hits = scan(paths, staged="--staged" in args)
    for p, i, name in hits[:200]:
        print(f"{p}:{i}: {name}")
    if hits:
        print(f"\n{len(hits)} credential-shaped strings found. Run `uv run siteseeing redact` in pipeline/ "
              "(or remove them by hand) before committing.", file=sys.stderr)
        return 1
    print(f"No credentials found in {len(paths)} files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
