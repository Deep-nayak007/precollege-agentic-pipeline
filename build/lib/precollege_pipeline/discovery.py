from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List
from urllib.parse import urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup

from .config import DEFAULT_MAX_CANDIDATES_PER_SOURCE, DISCOVERY_LINK_HINTS, PROGRAM_KEYWORDS
from .fetcher import WebFetcher
from .models import TrustedSource

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class DiscoveredCandidate:
    url: str
    provider: str
    discovered_from: str


def _canonicalize(url: str) -> str:
    parsed = urlparse(url)
    cleaned = parsed._replace(fragment="", query="")
    return urlunparse(cleaned)


def _domain(url: str) -> str:
    return urlparse(url).netloc.lower()


def _same_domain(a: str, b: str) -> bool:
    da = _domain(a)
    db = _domain(b)
    return da == db or da.endswith(f".{db}") or db.endswith(f".{da}")


class DiscoveryAgent:
    def __init__(self, fetcher: WebFetcher, sources: List[TrustedSource]) -> None:
        self.fetcher = fetcher
        self.sources = sources

    def discover(self, max_candidates_per_source: int = DEFAULT_MAX_CANDIDATES_PER_SOURCE) -> List[DiscoveredCandidate]:
        discovered: Dict[str, DiscoveredCandidate] = {}

        for source in self.sources:
            response = self.fetcher.fetch(source.url)
            if not response:
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            source_candidates: Dict[str, DiscoveredCandidate] = {}

            page_text = soup.get_text(" ", strip=True).lower()
            if any(keyword in page_text for keyword in PROGRAM_KEYWORDS):
                root_url = _canonicalize(source.url)
                source_candidates[root_url] = DiscoveredCandidate(
                    url=root_url,
                    provider=source.provider,
                    discovered_from=source.url,
                )

            for anchor in soup.find_all("a", href=True):
                href = anchor.get("href", "")
                anchor_text = anchor.get_text(" ", strip=True)
                absolute = _canonicalize(urljoin(source.url, href))
                parsed = urlparse(absolute)
                if parsed.scheme not in {"http", "https"}:
                    continue
                if not _same_domain(absolute, source.url):
                    continue
                if absolute.endswith(".pdf"):
                    continue

                haystack = f"{href} {anchor_text}".lower()
                if not any(hint in haystack for hint in DISCOVERY_LINK_HINTS):
                    continue

                source_candidates[absolute] = DiscoveredCandidate(
                    url=absolute,
                    provider=source.provider,
                    discovered_from=source.url,
                )

            for candidate in list(source_candidates.values())[:max_candidates_per_source]:
                discovered[candidate.url] = candidate

        LOGGER.info("Discovery finished with %d unique candidate URLs", len(discovered))
        return list(discovered.values())
