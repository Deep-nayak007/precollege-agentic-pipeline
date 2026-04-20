from pathlib import Path

from precollege_pipeline.pipeline import AgenticPipeline


def test_offline_pipeline_produces_verified_programs(tmp_path: Path):
    output_dir = tmp_path / "output"
    raw_dir = output_dir / "raw"

    pipeline = AgenticPipeline(offline=True, output_dir=output_dir, raw_dir=raw_dir)
    result = pipeline.run(max_programs=20, min_verification_score=0.4)

    assert result.candidates_found > 0
    assert result.programs_extracted >= 4
    assert result.programs_verified >= 4
    assert (output_dir / "programs.json").exists()
    assert (output_dir / "programs.csv").exists()
    assert (output_dir / "programs.db").exists()
