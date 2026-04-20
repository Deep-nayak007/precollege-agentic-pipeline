# 3-Minute Demo Script (Round 2)

## 0:00 - 0:30 (Problem framing)
"For this demo, I built an agentic data pipeline to support a new Vantion feature: matching high school users to pre-college programs. The pipeline focuses on data quality for two critical fields: eligibility and application deadline."

## 0:30 - 1:15 (Architecture)
"The system has three agents: Discovery, Extraction, and Verification. Discovery finds candidate program URLs from trusted university sources. Extraction converts semi-structured pages into structured records. Verification corroborates fields like deadline and eligibility from support pages and assigns a confidence score."

## 1:15 - 2:00 (Live terminal demo)
Run:
```bash
precollege run --offline --max-programs 30 --min-verification 0.4
```
Narration:
"This runs the full pipeline and persists outputs in JSON, CSV, and SQLite."

## 2:00 - 2:30 (Data quality proof)
Open `data/output/programs.csv`.
Narration:
"Here you can see structured fields, including normalized deadlines, eligibility, grade ranges, and verification status. Evidence snippets are also stored for traceability."

## 2:30 - 3:00 (Product impact)
Run:
```bash
precollege sample-profile
precollege match --profile data/sample_student_profile.json --top-k 5
```
Narration:
"This ranking step demonstrates how the pipeline directly powers personalized matching in the product."
