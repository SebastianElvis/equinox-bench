from __future__ import annotations

import yaml
from pathlib import Path

from tla_agent_bench.intake import validate_intake_task


ROOT = Path(__file__).resolve().parents[1]
TASKS = {
    "saswap-succinct-atomic-swap": 8,
    "minimalstdlib-lockfree-skiplist-reclamation": 8,
    "alexander-dual-writes-vector-clock": 6,
}


def test_new_ready_source_packages_are_hash_closed_and_documented() -> None:
    for task_id, expected_files in TASKS.items():
        package = ROOT / "dataset" / "tasks" / task_id
        task, validation = validate_intake_task(package / "hidden-eval-data/manifest.yaml")

        assert validation["valid"] is True
        assert validation["files_verified"] == expected_files
        assert validation["prompt_verified"] is True
        assert task.source_record.configs
        rationale = (package / "README.md").read_text(encoding="utf-8")
        assert "## Summary" in rationale
        assert "## Why selected" in rationale
        assert "## Criteria" in rationale
        assert "## Records" in rationale
        assert "## Source record" in rationale
        assert "https://github.com/" in rationale


def test_new_source_smoke_results_remain_diagnostic() -> None:
    saswap = yaml.safe_load(
        (
            ROOT / "dataset/tasks/saswap-succinct-atomic-swap/analysis/bounded-execution.yaml"
        ).read_text(encoding="utf-8")
    )
    skiplist = yaml.safe_load(
        (
            ROOT
            / "dataset/tasks/minimalstdlib-lockfree-skiplist-reclamation/analysis/bounded-execution.yaml"
        ).read_text(encoding="utf-8")
    )

    assert saswap["diagnostic_only"] is True
    assert saswap["source_validation"]["valid"] is True
    assert saswap["sany"]["passed"] is True
    assert saswap["diagnostic_passed"] is True
    assert saswap["checks"]["original_tlc"] is True
    assert saswap["tlc"][0]["passed"] is True
    assert skiplist["diagnostic_only"] is True
    assert skiplist["source_validation"]["valid"] is True
    assert skiplist["sany"]["passed"] is True
    assert skiplist["diagnostic_passed"] is True
    assert len(skiplist["tlc"]) == 5
    assert all(config["passed"] for config in skiplist["tlc"])


def test_vector_clock_source_smoke_preserves_expected_counterexample() -> None:
    report = yaml.safe_load(
        (
            ROOT
            / "dataset/tasks/alexander-dual-writes-vector-clock/analysis/bounded-execution.yaml"
        ).read_text(encoding="utf-8")
    )

    # TLC ran the model and reported a violated liveness property. The source
    # executed inside the budget, which is what a bounded execution states, so
    # the record keeps the counterexample without calling the source unusable.
    assert report["diagnostic_only"] is True
    assert report["source_validation"]["valid"] is True
    assert report["sany"]["passed"] is True
    assert report["diagnostic_passed"] is True
    assert len(report["tlc"]) == 1
    assert report["tlc"][0]["exit_code"] == 13
    assert report["tlc"][0]["violation"] == "liveness"
    assert report["tlc"][0]["exhaustive"] is False
    assert report["tlc"][0]["states_found"] == 325
    assert report["tlc"][0]["distinct_states"] == 201
