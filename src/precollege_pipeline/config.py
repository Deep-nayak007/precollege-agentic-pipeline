from __future__ import annotations

from pathlib import Path

from .models import TrustedSource

def _resolve_project_root() -> Path:
    """Resolve project root robustly for editable and non-editable installs."""
    markers = [("data", "fixtures", "manifest.json"), ("pyproject.toml",)]

    candidates = [Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents]
    seen: set[Path] = set()

    for base in candidates:
        if base in seen:
            continue
        seen.add(base)
        for marker in markers:
            if (base.joinpath(*marker)).exists():
                return base

    # Safe fallback: current working directory.
    return Path.cwd()


PROJECT_ROOT = _resolve_project_root()
DATA_DIR = PROJECT_ROOT / "data"
FIXTURES_DIR = DATA_DIR / "fixtures"
OUTPUT_DIR = DATA_DIR / "output"
RAW_DIR = OUTPUT_DIR / "raw"

TRUSTED_SOURCES = [
    TrustedSource(url="https://summer.mit.edu/", provider="MIT"),
    TrustedSource(url="https://precollegiate.sps.columbia.edu/", provider="Columbia University"),
    TrustedSource(url="https://summer.harvard.edu/high-school-programs/", provider="Harvard University"),
    TrustedSource(url="https://summer.stanford.edu/", provider="Stanford University"),
    TrustedSource(url="https://www.bu.edu/summer/high-school-programs/", provider="Boston University"),
]

PROGRAM_KEYWORDS = [
    "pre-college",
    "precollege",
    "high school",
    "summer program",
    "summer school",
    "academy",
    "institute",
]

DISCOVERY_LINK_HINTS = [
    "program",
    "pre-college",
    "precollege",
    "high-school",
    "highschool",
    "summer",
    "academy",
]

SUPPORT_PAGE_HINTS = [
    "apply",
    "application",
    "deadline",
    "eligibility",
    "requirement",
    "admission",
]

DEFAULT_MAX_CANDIDATES_PER_SOURCE = 20
DEFAULT_REQUEST_TIMEOUT_SEC = 15
