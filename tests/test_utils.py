from datetime import date, datetime

from precollege_pipeline.utils import parse_deadline_date, parse_grade_range


def test_parse_grade_range_numeric():
    minimum, maximum = parse_grade_range("Eligibility: students in grades 10-12")
    assert minimum == 10
    assert maximum == 12


def test_parse_grade_range_rising():
    minimum, maximum = parse_grade_range("Open to rising juniors and seniors")
    assert minimum == 11
    assert maximum == 12


def test_parse_deadline_date_rolls_forward_for_old_parsed_date():
    now = datetime(2026, 5, 1)
    parsed = parse_deadline_date("Application deadline: January 15", now=now)
    assert parsed == date(2027, 1, 15)
