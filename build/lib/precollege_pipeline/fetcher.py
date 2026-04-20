from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

import requests

from .config import DEFAULT_REQUEST_TIMEOUT_SEC

LOGGER = logging.getLogger(__name__)


@dataclass
class FetchResponse:
    url: str
    text: str
    status_code: int
    from_fixture: bool = False


class WebFetcher:
    def __init__(
        self,
        offline: bool = False,
        fixture_manifest_path: Optional[Path] = None,
        request_timeout_sec: int = DEFAULT_REQUEST_TIMEOUT_SEC,
    ) -> None:
        self.offline = offline
        self.request_timeout_sec = request_timeout_sec
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Walnutech-DemoBot/1.0 "
                    "(+https://vantion.com; data engineering internship pipeline demo)"
                )
            }
        )
        self._cache: Dict[str, FetchResponse] = {}

        self.fixture_manifest: Dict[str, str] = {}
        if fixture_manifest_path and fixture_manifest_path.exists():
            self.fixture_manifest = json.loads(fixture_manifest_path.read_text(encoding="utf-8"))
            self._fixture_base_dir = fixture_manifest_path.parent
        else:
            self._fixture_base_dir = Path(".")

    def fetch(self, url: str) -> Optional[FetchResponse]:
        if url in self._cache:
            return self._cache[url]

        if self.offline:
            response = self._fetch_from_fixture(url)
            if response:
                self._cache[url] = response
            return response

        try:
            res = self.session.get(url, timeout=self.request_timeout_sec)
            if res.status_code >= 400:
                LOGGER.warning("HTTP %s for %s", res.status_code, url)
                return None
            response = FetchResponse(url=url, text=res.text, status_code=res.status_code)
            self._cache[url] = response
            return response
        except requests.RequestException as exc:
            LOGGER.warning("Request failed for %s: %s", url, exc)
            return None

    def _fetch_from_fixture(self, url: str) -> Optional[FetchResponse]:
        mapped_file = self.fixture_manifest.get(url)
        if not mapped_file:
            LOGGER.debug("No fixture mapped for URL %s", url)
            return None

        path = self._fixture_base_dir / mapped_file
        if not path.exists():
            LOGGER.warning("Fixture file missing for %s (%s)", url, path)
            return None

        text = path.read_text(encoding="utf-8")
        return FetchResponse(url=url, text=text, status_code=200, from_fixture=True)
