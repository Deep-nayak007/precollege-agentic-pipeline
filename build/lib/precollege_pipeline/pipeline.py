from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence

from .config import FIXTURES_DIR, OUTPUT_DIR, RAW_DIR, TRUSTED_SOURCES
from .discovery import DiscoveryAgent, DiscoveredCandidate
from .extraction import ExtractionAgent
from .fetcher import WebFetcher
from .models import ProgramRecord, TrustedSource
from .storage import OutputWriter
from .utils import slugify
from .verification import VerificationAgent

LOGGER = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    candidates_found: int
    programs_extracted: int
    programs_verified: int
    output_paths: dict[str, Path]
    programs: List[ProgramRecord]


class AgenticPipeline:
    def __init__(
        self,
        offline: bool = False,
        sources: Sequence[TrustedSource] = TRUSTED_SOURCES,
        output_dir: Path = OUTPUT_DIR,
        raw_dir: Path = RAW_DIR,
    ) -> None:
        self.offline = offline
        self.sources = list(sources)
        self.output_dir = output_dir
        self.raw_dir = raw_dir
        self.raw_dir.mkdir(parents=True, exist_ok=True)

        fixture_manifest_path = FIXTURES_DIR / "manifest.json"
        self.fetcher = WebFetcher(offline=offline, fixture_manifest_path=fixture_manifest_path)
        self.discovery_agent = DiscoveryAgent(self.fetcher, self.sources)
        self.extraction_agent = ExtractionAgent()
        self.verification_agent = VerificationAgent(self.fetcher)
        self.writer = OutputWriter(self.output_dir)

    def run(
        self,
        max_candidates_per_source: int = 20,
        max_programs: int = 40,
        min_verification_score: float = 0.40,
    ) -> PipelineResult:
        candidates = self.discovery_agent.discover(max_candidates_per_source=max_candidates_per_source)
        LOGGER.info("Candidates discovered: %d", len(candidates))

        extracted_programs: List[ProgramRecord] = []

        for candidate in candidates:
            if len(extracted_programs) >= max_programs:
                break

            response = self.fetcher.fetch(candidate.url)
            if not response:
                continue

            self._write_raw_snapshot(candidate, response.text)
            program = self.extraction_agent.extract(candidate, response.text)
            if not program:
                continue

            verified = self.verification_agent.verify(program, response.text)
            if verified.verification_score >= min_verification_score:
                extracted_programs.append(verified)

        deduped = self._dedupe(extracted_programs)
        deduped.sort(key=lambda r: (r.verification_score, r.program_name.lower()), reverse=True)

        output_paths = self.writer.write_all(deduped)
        verified_count = sum(1 for p in deduped if p.verification_status.value == "verified")

        return PipelineResult(
            candidates_found=len(candidates),
            programs_extracted=len(deduped),
            programs_verified=verified_count,
            output_paths=output_paths,
            programs=deduped,
        )

    def _write_raw_snapshot(self, candidate: DiscoveredCandidate, html: str) -> None:
        filename = f"{slugify(candidate.provider)}-{slugify(candidate.url)}.html"
        path = self.raw_dir / filename
        path.write_text(html, encoding="utf-8")

    @staticmethod
    def _dedupe(records: List[ProgramRecord]) -> List[ProgramRecord]:
        best_by_id: dict[str, ProgramRecord] = {}
        for record in records:
            existing = best_by_id.get(record.program_id)
            if not existing or record.verification_score > existing.verification_score:
                best_by_id[record.program_id] = record
        return list(best_by_id.values())
