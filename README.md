# Agentic Pre-College Program Pipeline (Walnutech Round 2 Demo)

This project implements an **agentic data pipeline** that discovers, extracts, verifies, and matches pre-college programs for high school students. It is designed as a practical foundation for a Vantion feature that matches users to relevant pre-college opportunities.

## What this solves

- Discovers candidate pre-college program pages from trusted university sources
- Extracts structured attributes from semi-structured web pages
- Verifies high-impact fields (especially **eligibility** and **application deadlines**) with confidence scoring
- Persists clean data to JSON/CSV/SQLite for downstream product usage
- Matches student profiles to programs with an explainable ranking score

## Architecture

```
Trusted Sources
   -> DiscoveryAgent
   -> ExtractionAgent
   -> VerificationAgent
   -> Structured Program Records
   -> OutputWriter (JSON/CSV/SQLite)
   -> MatchingEngine (student -> ranked programs)
```

### Agents

1. `DiscoveryAgent`
- Crawls trusted seed pages (MIT, Columbia, Harvard, Stanford, BU)
- Finds likely program URLs by keyword/link heuristics

2. `ExtractionAgent`
- Converts HTML pages into structured records
- Extracts: `program_name`, `provider`, `eligibility_summary`, `grades_min/max`, `application_deadline`, `tuition_usd`, `modality`, and evidence snippets

3. `VerificationAgent`
- Looks for support pages (apply/eligibility/admissions)
- Corroborates deadline + eligibility
- Produces `verification_score` and `verification_status`

## Project structure

```
.
├── data
│   ├── fixtures                 # Offline deterministic demo pages
│   └── output                   # Pipeline outputs
├── src/precollege_pipeline
│   ├── cli.py                   # CLI entrypoint
│   ├── config.py                # Constants and trusted sources
│   ├── discovery.py             # DiscoveryAgent
│   ├── extraction.py            # ExtractionAgent
│   ├── fetcher.py               # Live + fixture fetch abstraction
│   ├── matching.py              # Matching engine
│   ├── models.py                # Pydantic schemas
│   ├── pipeline.py              # Orchestration
│   ├── storage.py               # JSON/CSV/SQLite writes
│   └── verification.py          # VerificationAgent
├── tests
├── pyproject.toml
└── requirements.txt
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Alternative:

```bash
pip install -r requirements.txt
pip install -e .
```

## Run the pipeline

### Option A: Offline deterministic mode (recommended for demo reliability)

```bash
precollege run --offline --max-programs 30 --min-verification 0.4
```

### Option B: Live crawl mode (real web pages)

```bash
precollege run --live --max-programs 30 --min-verification 0.4
```

## Run matching

Create a sample profile:

```bash
precollege sample-profile
```

Rank matches:

```bash
precollege match --profile data/sample_student_profile.json --top-k 5
```

## Outputs

Generated under `data/output/`:

- `programs.json` - full structured program records
- `programs.csv` - analyst-friendly table
- `programs.db` - SQLite DB with:
  - `programs` table
  - `evidence` table

## Why this is strong for the interview

- Shows practical **agentic decomposition** (discovery/extraction/verification)
- Demonstrates **data quality thinking** (evidence, confidence scores, corroboration)
- Provides a direct **product hook** (student-program matching)
- Includes tests and reproducible offline demo mode

## Quick 3-minute demo flow

1. Show architecture in this README.
2. Run `precollege run --offline` and show extracted + verified counts.
3. Open `data/output/programs.csv` and highlight deadline + eligibility fields.
4. Run `precollege match --profile data/sample_student_profile.json` to show user-facing value.

## Testing

```bash
pytest
```

## Notes

- This demo uses heuristic extraction for portability and reliability.
- You can extend it with an LLM-based extraction/verifier step later, while preserving the same schemas and storage contracts.
