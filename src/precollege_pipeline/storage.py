from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterable

import pandas as pd

from .models import ProgramRecord


class OutputWriter:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write_all(self, programs: Iterable[ProgramRecord]) -> dict[str, Path]:
        records = list(programs)
        flat = [r.to_flat_dict() for r in records]

        json_path = self.output_dir / "programs.json"
        csv_path = self.output_dir / "programs.csv"
        sqlite_path = self.output_dir / "programs.db"

        json_payload = [r.model_dump(mode="json") for r in records]
        json_path.write_text(json.dumps(json_payload, indent=2), encoding="utf-8")

        df = pd.DataFrame(flat)
        if not df.empty:
            df.sort_values(by=["verification_score", "program_name"], ascending=[False, True], inplace=True)
        df.to_csv(csv_path, index=False)

        self._write_sqlite(sqlite_path, records, df)

        return {
            "json": json_path,
            "csv": csv_path,
            "sqlite": sqlite_path,
        }

    @staticmethod
    def _write_sqlite(sqlite_path: Path, records: list[ProgramRecord], program_df: pd.DataFrame) -> None:
        with sqlite3.connect(sqlite_path) as conn:
            program_df.to_sql("programs", conn, if_exists="replace", index=False)

            evidence_rows = []
            for record in records:
                for item in record.evidence:
                    evidence_rows.append(
                        {
                            "program_id": record.program_id,
                            "field": item.field,
                            "snippet": item.snippet,
                            "source_url": item.source_url,
                            "extracted_at": item.extracted_at.isoformat(),
                        }
                    )
            evidence_df = pd.DataFrame(evidence_rows)
            if evidence_df.empty:
                evidence_df = pd.DataFrame(
                    columns=["program_id", "field", "snippet", "source_url", "extracted_at"]
                )
            evidence_df.to_sql("evidence", conn, if_exists="replace", index=False)
