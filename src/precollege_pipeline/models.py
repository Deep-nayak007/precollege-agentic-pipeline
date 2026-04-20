from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    NEEDS_REVIEW = "needs_review"
    REJECTED = "rejected"


class Modality(str, Enum):
    IN_PERSON = "in_person"
    ONLINE = "online"
    HYBRID = "hybrid"
    UNKNOWN = "unknown"


class EvidenceItem(BaseModel):
    field: str
    snippet: str
    source_url: str
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProgramRecord(BaseModel):
    program_id: str
    program_name: str
    provider: str
    source_url: str

    application_deadline: Optional[date] = None
    deadline_text: Optional[str] = None
    eligibility_summary: Optional[str] = None

    grades_min: Optional[int] = None
    grades_max: Optional[int] = None
    min_age: Optional[int] = None
    max_age: Optional[int] = None

    location: Optional[str] = None
    modality: Modality = Modality.UNKNOWN
    tuition_usd: Optional[float] = None

    verification_score: float = 0.0
    verification_status: VerificationStatus = VerificationStatus.NEEDS_REVIEW

    evidence: List[EvidenceItem] = Field(default_factory=list)
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def to_flat_dict(self) -> Dict[str, object]:
        return {
            "program_id": self.program_id,
            "program_name": self.program_name,
            "provider": self.provider,
            "source_url": self.source_url,
            "application_deadline": self.application_deadline.isoformat() if self.application_deadline else None,
            "deadline_text": self.deadline_text,
            "eligibility_summary": self.eligibility_summary,
            "grades_min": self.grades_min,
            "grades_max": self.grades_max,
            "min_age": self.min_age,
            "max_age": self.max_age,
            "location": self.location,
            "modality": self.modality.value,
            "tuition_usd": self.tuition_usd,
            "verification_score": self.verification_score,
            "verification_status": self.verification_status.value,
            "discovered_at": self.discovered_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "evidence_count": len(self.evidence),
        }


class StudentProfile(BaseModel):
    student_id: str = "demo-student"
    grade_level: int
    interests: List[str] = Field(default_factory=list)
    max_budget_usd: Optional[float] = None
    preferred_modality: Optional[Modality] = None
    location_preference: Optional[str] = None


class ProgramMatch(BaseModel):
    program_id: str
    program_name: str
    source_url: str
    score: float
    reasons: List[str] = Field(default_factory=list)


@dataclass(frozen=True)
class TrustedSource:
    url: str
    provider: str
