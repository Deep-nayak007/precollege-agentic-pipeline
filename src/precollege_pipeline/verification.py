from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .config import SUPPORT_PAGE_HINTS
from .fetcher import WebFetcher
from .models import EvidenceItem, ProgramRecord, VerificationStatus
from .utils import extract_first_matching_sentence, parse_deadline_date

LOGGER = logging.getLogger(__name__)


class VerificationAgent:
    def __init__(self, fetcher: WebFetcher) -> None:
        self.fetcher = fetcher

    def verify(self, program: ProgramRecord, primary_html: str) -> ProgramRecord:
        score = 0.0

        if program.application_deadline is not None and program.deadline_text:
            score += 0.35
        if program.eligibility_summary:
            score += 0.20
        if program.grades_min is not None or program.grades_max is not None:
            score += 0.10

        support_links = self._extract_support_links(program.source_url, primary_html)
        deadline_corroborated = False
        eligibility_corroborated = False

        for link in support_links[:3]:
            response = self.fetcher.fetch(link)
            if not response:
                continue

            text = BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True)
            deadline_sentence = extract_first_matching_sentence(
                text,
                patterns=[r"application deadline", r"deadline", r"apply by", r"applications? due"],
            )
            eligibility_sentence = extract_first_matching_sentence(
                text,
                patterns=[r"eligibility", r"eligible", r"grades?\s*\d", r"high school", r"rising"],
            )

            if program.application_deadline and deadline_sentence:
                corroborated_date = parse_deadline_date(deadline_sentence)
                if corroborated_date and corroborated_date == program.application_deadline:
                    deadline_corroborated = True
                    program.evidence.append(
                        EvidenceItem(
                            field="deadline_corroboration",
                            snippet=deadline_sentence[:350],
                            source_url=link,
                        )
                    )

            if program.eligibility_summary and eligibility_sentence:
                if self._eligibility_overlap(program.eligibility_summary, eligibility_sentence):
                    eligibility_corroborated = True
                    program.evidence.append(
                        EvidenceItem(
                            field="eligibility_corroboration",
                            snippet=eligibility_sentence[:350],
                            source_url=link,
                        )
                    )

        if deadline_corroborated:
            score += 0.20
        if eligibility_corroborated:
            score += 0.15

        # Freshness heuristic: pages mentioning current/next year are more reliable.
        year_tokens = re.findall(r"\b(20\d{2})\b", primary_html)
        current_year = datetime.now(timezone.utc).year
        if any(int(y) in {current_year, current_year + 1} for y in year_tokens):
            score += 0.05

        program.verification_score = min(score, 1.0)
        program.verification_status = self._status_from_score(program)
        program.updated_at = datetime.now(timezone.utc)
        return program

    @staticmethod
    def _extract_support_links(base_url: str, html: str) -> List[str]:
        soup = BeautifulSoup(html, "html.parser")
        links: List[str] = []
        seen = set()
        for anchor in soup.find_all("a", href=True):
            href = anchor.get("href", "").strip()
            text = anchor.get_text(" ", strip=True).lower()
            haystack = f"{href.lower()} {text}"
            if not any(hint in haystack for hint in SUPPORT_PAGE_HINTS):
                continue
            absolute = urljoin(base_url, href)
            if absolute in seen:
                continue
            seen.add(absolute)
            links.append(absolute)
        return links

    @staticmethod
    def _status_from_score(program: ProgramRecord) -> VerificationStatus:
        required_fields_present = program.application_deadline is not None and bool(program.eligibility_summary)
        if program.verification_score >= 0.7 and required_fields_present:
            return VerificationStatus.VERIFIED
        if program.verification_score >= 0.4:
            return VerificationStatus.NEEDS_REVIEW
        return VerificationStatus.REJECTED

    @staticmethod
    def _eligibility_overlap(primary: str, secondary: str) -> bool:
        p = set(re.findall(r"\w+", primary.lower()))
        s = set(re.findall(r"\w+", secondary.lower()))
        if not p or not s:
            return False
        overlap = len(p.intersection(s)) / max(1, len(p))
        return overlap >= 0.3
