from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

import typer
from rich import print
from rich.table import Table

from .config import OUTPUT_DIR
from .matching import MatchingEngine
from .models import ProgramRecord, StudentProfile
from .pipeline import AgenticPipeline

app = typer.Typer(add_completion=False, help="Agentic data pipeline for pre-college program discovery")


@app.command()
def run(
    offline: bool = typer.Option(
        True,
        "--offline/--live",
        help="Use deterministic local fixtures (offline) or crawl trusted live pages (live).",
    ),
    max_programs: int = typer.Option(30, min=1, help="Maximum number of program pages to process."),
    min_verification: float = typer.Option(0.40, min=0.0, max=1.0, help="Minimum verification score to keep."),
    log_level: str = typer.Option("INFO", help="Python log level: DEBUG/INFO/WARNING/ERROR"),
) -> None:
    logging.basicConfig(level=getattr(logging, log_level.upper(), logging.INFO))
    pipeline = AgenticPipeline(offline=offline)
    result = pipeline.run(max_programs=max_programs, min_verification_score=min_verification)

    print("\n[bold green]Pipeline completed[/bold green]")
    print(f"Candidates found: [cyan]{result.candidates_found}[/cyan]")
    print(f"Programs extracted: [cyan]{result.programs_extracted}[/cyan]")
    print(f"Programs verified: [cyan]{result.programs_verified}[/cyan]")

    table = Table(title="Top Verified Programs")
    table.add_column("Program")
    table.add_column("Provider")
    table.add_column("Deadline")
    table.add_column("Score")
    table.add_column("Status")

    for record in result.programs[:8]:
        table.add_row(
            record.program_name,
            record.provider,
            record.application_deadline.isoformat() if record.application_deadline else "N/A",
            f"{record.verification_score:.2f}",
            record.verification_status.value,
        )

    print(table)
    print("\nOutput files:")
    for k, v in result.output_paths.items():
        print(f"- {k}: {v}")


@app.command()
def match(
    profile: Path = typer.Option(..., exists=True, file_okay=True, dir_okay=False, help="Path to student profile JSON"),
    top_k: int = typer.Option(5, min=1, max=20, help="Number of matches to display"),
    programs_json: Path = typer.Option(
        OUTPUT_DIR / "programs.json",
        help="Path to pipeline output programs JSON",
    ),
) -> None:
    if not programs_json.exists():
        raise typer.BadParameter(
            f"Programs file not found at {programs_json}. Run `precollege run --offline` first."
        )

    profile_payload = json.loads(profile.read_text(encoding="utf-8"))
    student_profile = StudentProfile.model_validate(profile_payload)

    program_payload = json.loads(programs_json.read_text(encoding="utf-8"))
    programs = [ProgramRecord.model_validate(item) for item in program_payload]

    matches = MatchingEngine().match(student_profile, programs, top_k=top_k)

    if not matches:
        print("[yellow]No matching programs were found for this profile.[/yellow]")
        return

    table = Table(title=f"Top {len(matches)} Program Matches")
    table.add_column("Rank")
    table.add_column("Program")
    table.add_column("Score")
    table.add_column("Reason Highlights")

    for idx, match_item in enumerate(matches, start=1):
        table.add_row(str(idx), match_item.program_name, f"{match_item.score:.3f}", "; ".join(match_item.reasons[:2]))

    print(table)


@app.command()
def sample_profile(path: Optional[Path] = typer.Option(None, help="Where to write sample profile JSON.")) -> None:
    destination = path or Path("data") / "sample_student_profile.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "student_id": "student-001",
        "grade_level": 11,
        "interests": ["engineering", "ai", "computer science"],
        "max_budget_usd": 5000,
        "preferred_modality": "in_person",
        "location_preference": "US",
    }
    destination.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Sample profile written to: {destination}")


if __name__ == "__main__":
    app()
