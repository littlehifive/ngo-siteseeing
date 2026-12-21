"""Repository paths. Everything is resolved from the repo root so commands work from any directory."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
SOURCES = DATA / "sources"
CAPTURES = DATA / "captures"  # committed: metadata, positioned text, computed measures
RAW = DATA / "raw"  # not committed: full-resolution screenshots, HTML, segments
LABELS = DATA / "labels"
CODEBOOK_DIR = ROOT / "pipeline" / "codebook"
SITE = ROOT / "site"
SITE_DATA = SITE / "public" / "data"
SITE_SHOTS = SITE / "public" / "shots"

DESKTOP = {"width": 1440, "height": 900}
MOBILE = {"width": 390, "height": 844}
FIRST_SCREEN_H = DESKTOP["height"]


def capture_dir(site_id: str) -> Path:
    return CAPTURES / site_id


def raw_dir(site_id: str) -> Path:
    return RAW / site_id
