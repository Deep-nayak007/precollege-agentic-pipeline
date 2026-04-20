from __future__ import annotations

import math
from datetime import date
from typing import Iterable, List

from .models import ProgramMatch, ProgramRecord, StudentProfile


class MatchingEngine:
    def match(self, profile: StudentProfile, programs: Iterable[ProgramRecord], top_k: int = 10) -> List[ProgramMatch]:
        matches: List[ProgramMatch] = []
        for program in programs:
            score, reasons = self._score_program(profile, program)
            if score <= 0:
                continue
            matches.append(
                ProgramMatch(
                    program_id=program.program_id,
                    program_name=program.program_name,
                    source_url=program.source_url,
                    score=round(score, 3),
                    reasons=reasons,
                )
            )

        matches.sort(key=lambda m: m.score, reverse=True)
        return matches[:top_k]

    def _score_program(self, profile: StudentProfile, program: ProgramRecord) -> tuple[float, List[str]]:
        reasons: List[str] = []
        score = 0.0

        grade_fit = self._grade_fit(profile.grade_level, program)
        score += 0.35 * grade_fit
        if grade_fit > 0:
            reasons.append("grade eligibility matches")

        deadline_score = self._deadline_score(program)
        score += 0.15 * deadline_score
        if deadline_score > 0:
            reasons.append("application window still actionable")

        interest_score = self._interest_score(profile.interests, program)
        score += 0.20 * interest_score
        if interest_score > 0:
            reasons.append("program text overlaps with student interests")

        modality_score = self._modality_score(profile, program)
        score += 0.10 * modality_score
        if modality_score > 0:
            reasons.append("modality aligns with preference")

        budget_score = self._budget_score(profile, program)
        score += 0.10 * budget_score
        if budget_score > 0:
            reasons.append("tuition appears within budget")

        # Trust verified records more heavily.
        score += 0.10 * max(0.0, min(program.verification_score, 1.0))

        return score, reasons

    @staticmethod
    def _grade_fit(student_grade: int, program: ProgramRecord) -> float:
        if program.grades_min is None and program.grades_max is None:
            return 0.5
        minimum = program.grades_min if program.grades_min is not None else 0
        maximum = program.grades_max if program.grades_max is not None else 12
        if minimum <= student_grade <= maximum:
            return 1.0
        # mild penalty if only one grade away
        if abs(student_grade - minimum) == 1 or abs(student_grade - maximum) == 1:
            return 0.3
        return 0.0

    @staticmethod
    def _deadline_score(program: ProgramRecord) -> float:
        if not program.application_deadline:
            return 0.4
        days_left = (program.application_deadline - date.today()).days
        if days_left < 0:
            return 0.0
        if days_left <= 14:
            return 1.0
        if days_left <= 45:
            return 0.85
        if days_left <= 90:
            return 0.7
        return 0.5

    @staticmethod
    def _interest_score(interests: List[str], program: ProgramRecord) -> float:
        if not interests:
            return 0.5
        haystack = f"{program.program_name} {program.eligibility_summary or ''}".lower()
        hits = sum(1 for interest in interests if interest.lower() in haystack)
        if hits == 0:
            return 0.0
        return min(1.0, hits / max(1, len(interests)))

    @staticmethod
    def _modality_score(profile: StudentProfile, program: ProgramRecord) -> float:
        if profile.preferred_modality is None:
            return 0.5
        if program.modality == profile.preferred_modality:
            return 1.0
        if program.modality.value == "hybrid":
            return 0.7
        return 0.0

    @staticmethod
    def _budget_score(profile: StudentProfile, program: ProgramRecord) -> float:
        if profile.max_budget_usd is None or program.tuition_usd is None:
            return 0.5
        if program.tuition_usd <= profile.max_budget_usd:
            return 1.0
        overage_ratio = (program.tuition_usd - profile.max_budget_usd) / max(1.0, profile.max_budget_usd)
        return max(0.0, 1.0 - math.sqrt(max(0.0, overage_ratio)))
