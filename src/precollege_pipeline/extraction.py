from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Optional

from bs4 import BeautifulSoup

from .config import PROGRAM_KEYWORDS
from .discovery import DiscoveredCandidate
from .models import EvidenceItem, Modality, ProgramRecord
from .utils import (
    extract_first_matching_sentence,
    parse_deadline_date,
    parse_grade_range,
    parse_modality,
    parse_tuition_usd,
    slugify,
)

LOGGER = logging.getLogger(__name__)


class ExtractionAgent:
    def extract(self, candidate: DiscoveredCandidate, html: str) -> Optional[ProgramRecord]:
        soup = BeautifulSoup(html, "html.parser")

        visible_text = soup.get_text(" ", strip=True)
        text_lower = visible_text.lower()

        if not any(keyword in text_lower for keyword in PROGRAM_KEYWORDS):
            LOGGER.debug("Skipping non-program page: %s", candidate.url)
            return None

        title = self._extract_title(soup)
        if not title:
            return None

        deadline_sentence = extract_first_matching_sentence(
            visible_text,
            patterns=[
                r"application deadline",
                r"deadline",
                r"apply by",
                r"applications? (close|due)",
                r"last date to apply",
            ],
        )
        deadline_date = parse_deadline_date(deadline_sentence)

        eligibility_sentence = extract_first_matching_sentence(
            visible_text,
            patterns=[
                r"eligible",
                r"eligibility",
                r"grades?\s*\d",
                r"rising\s+(freshmen|sophomores|juniors|seniors)",
                r"high school",
            ],
        )

        grades_min, grades_max = parse_grade_range(eligibility_sentence or visible_text)
        min_age, max_age = self._extract_age_range(visible_text)

        modality = Modality(parse_modality(visible_text))
        tuition_usd = parse_tuition_usd(visible_text)

        evidence = []
        if eligibility_sentence:
            evidence.append(
                EvidenceItem(field="eligibility", snippet=eligibility_sentence[:350], source_url=candidate.url)
            )
        if deadline_sentence:
            evidence.append(EvidenceItem(field="deadline", snippet=deadline_sentence[:350], source_url=candidate.url))

        normalized_title = self._normalize_title(title, candidate.provider)

        now = datetime.now(timezone.utc)
        return ProgramRecord(
            program_id=slugify(f"{candidate.provider}-{normalized_title}"),
            program_name=normalized_title,
            provider=candidate.provider,
            source_url=candidate.url,
            application_deadline=deadline_date,
            deadline_text=deadline_sentence,
            eligibility_summary=eligibility_sentence,
            grades_min=grades_min,
            grades_max=grades_max,
            min_age=min_age,
            max_age=max_age,
            location=self._extract_location(visible_text),
            modality=modality,
            tuition_usd=tuition_usd,
            evidence=evidence,
            discovered_at=now,
            updated_at=now,
        )

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> Optional[str]:
        h1 = soup.find("h1")
        if h1:
            t = h1.get_text(" ", strip=True)
            if t:
                return t

        if soup.title and soup.title.text:
            return soup.title.text.strip()
        return None

    @staticmethod
    def _normalize_title(title: str, provider: str) -> str:
        compact = re.sub(r"\s+", " ", title).strip()
        for suffix in [provider, "|", "-", "Home"]:
            compact = compact.replace(suffix, "").strip()
        return compact[:160]

    @staticmethod
    def _extract_age_range(text: str) -> tuple[Optional[int], Optional[int]]:
        age_range = re.search(r"ages?\s*(\d{1,2})\s*(?:-|to|through)\s*(\d{1,2})", text, flags=re.IGNORECASE)
        if age_range:
            a = int(age_range.group(1))
            b = int(age_range.group(2))
            return min(a, b), max(a, b)

        single = re.search(r"ages?\s*(\d{1,2})\+", text, flags=re.IGNORECASE)
        if single:
            return int(single.group(1)), None

        return None, None

    @staticmethod
    def _extract_location(text: str) -> Optional[str]:
        location_patterns = [
            r"located in ([A-Z][a-z]+(?:,\s*[A-Z][a-z]+)?)",
            r"on campus in ([A-Z][a-z]+(?:,\s*[A-Z][a-z]+)?)",
        ]
        for pattern in location_patterns:
            m = re.search(pattern, text)
            if m:
                return m.group(1)
        return None
