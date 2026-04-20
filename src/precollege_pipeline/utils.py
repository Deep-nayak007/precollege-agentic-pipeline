from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Iterable, Optional, Sequence, Tuple

from dateutil import parser as date_parser

GRADE_NAME_TO_NUM = {
    "freshman": 9,
    "freshmen": 9,
    "sophomore": 10,
    "sophomores": 10,
    "junior": 11,
    "juniors": 11,
    "senior": 12,
    "seniors": 12,
}


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower())
    cleaned = re.sub(r"-+", "-", cleaned)
    return cleaned.strip("-")


def sentence_candidates(text: str) -> Sequence[str]:
    normalized = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+", normalized)
    return [p.strip() for p in parts if p.strip()]


def extract_first_matching_sentence(text: str, patterns: Iterable[str]) -> Optional[str]:
    compiled = [re.compile(p, flags=re.IGNORECASE) for p in patterns]
    for sentence in sentence_candidates(text):
        if any(pattern.search(sentence) for pattern in compiled):
            return sentence
    return None


def parse_deadline_date(deadline_text: Optional[str], now: Optional[datetime] = None) -> Optional[date]:
    if not deadline_text:
        return None

    now = now or datetime.now(timezone.utc)
    try:
        parsed = date_parser.parse(deadline_text, fuzzy=True, default=now)
    except (ValueError, OverflowError):
        return None

    explicit_year_present = bool(re.search(r"\b20\d{2}\b", deadline_text))
    # If no explicit year is provided and parsed date is already in the past,
    # interpret it as the next admissions cycle.
    if not explicit_year_present and parsed.date() < now.date():
        try:
            parsed = parsed.replace(year=parsed.year + 1)
        except ValueError:
            pass
    return parsed.date()


def parse_grade_range(text: str) -> Tuple[Optional[int], Optional[int]]:
    if not text:
        return None, None

    normalized = text.lower()

    # Pattern: grades 9-12, grade 10 to 11, for 9th through 12th grade
    range_pattern = re.compile(
        r"(?:grade|grades)?\s*(\d{1,2})(?:st|nd|rd|th)?\s*(?:-|to|through|and)\s*(\d{1,2})(?:st|nd|rd|th)?\s*(?:grade|grades)?",
        flags=re.IGNORECASE,
    )
    range_match = range_pattern.search(normalized)
    if range_match:
        a = int(range_match.group(1))
        b = int(range_match.group(2))
        return min(a, b), max(a, b)

    # Pattern: rising juniors and seniors
    rising_pattern = re.compile(r"rising\s+([a-z]+)(?:\s+and\s+([a-z]+))?", flags=re.IGNORECASE)
    rising_match = rising_pattern.search(normalized)
    if rising_match:
        first = GRADE_NAME_TO_NUM.get(rising_match.group(1), None)
        second = GRADE_NAME_TO_NUM.get(rising_match.group(2), first) if rising_match.group(2) else first
        if first:
            if second:
                return min(first, second), max(first, second)
            return first, first

    # Pattern: high school students -> broad estimate 9-12
    if re.search(r"high\s*school", normalized, flags=re.IGNORECASE):
        return 9, 12

    return None, None


def parse_modality(text: str) -> str:
    t = text.lower()
    has_online = "online" in t or "virtual" in t or "remote" in t
    has_inperson = "in-person" in t or "in person" in t or "on campus" in t or "residential" in t
    if has_online and has_inperson:
        return "hybrid"
    if has_online:
        return "online"
    if has_inperson:
        return "in_person"
    return "unknown"


def parse_tuition_usd(text: str) -> Optional[float]:
    match = re.search(r"\$\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?)", text)
    if not match:
        return None
    value = match.group(1).replace(",", "")
    try:
        return float(value)
    except ValueError:
        return None
