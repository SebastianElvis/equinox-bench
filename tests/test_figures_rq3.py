from __future__ import annotations

from pathlib import Path

import pytest

from data_analysis.cli import _parser
from data_analysis.figures import RQ3FigureData, parse_rq3, render_rq3


def _record() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "kind": "rq3_repeat_experiment_results",
        "confirmation_attempts": 3,
        "overall": {
            "tasks": 11,
            "recovered_tasks": 4,
            "recovery_curve": [
                {"attempt": 1, "seed": 4, "recovered_tasks": 1},
                {"attempt": 2, "seed": 5, "recovered_tasks": 1},
                {"attempt": 3, "seed": 6, "recovered_tasks": 4},
            ],
        },
        "by_stratum": {
            "stable_gate": {
                "tasks": 8,
                "gate_evaluable_tasks": 6,
                "repeated_original_gate_tasks": 5,
            },
            "mixed_gate": {
                "tasks": 3,
                "gate_evaluable_tasks": 2,
                "converged_gate_tasks": 2,
            },
        },
    }


def test_parse_rq3_reads_recovery_and_gate_counts() -> None:
    assert parse_rq3(_record()) == RQ3FigureData(
        attempts=(1, 2, 3),
        recovered_tasks=(1, 1, 4),
        task_count=11,
        stable_gate_tasks=8,
        stable_gate_evaluable_tasks=6,
        repeated_original_gate_tasks=5,
        mixed_gate_tasks=3,
        mixed_gate_evaluable_tasks=2,
        converged_gate_tasks=2,
    )


def test_parse_rq3_rejects_a_decreasing_recovery_curve() -> None:
    record = _record()
    record["overall"]["recovery_curve"][2]["recovered_tasks"] = 0

    with pytest.raises(ValueError, match="recovery curve decreases"):
        parse_rq3(record)


def test_parse_rq3_rejects_an_unknown_schema() -> None:
    record = _record()
    record["schema_version"] = "2.0"

    with pytest.raises(ValueError, match="schema version"):
        parse_rq3(record)


def test_parse_rq3_rejects_inconsistent_stratum_counts() -> None:
    record = _record()
    record["by_stratum"]["mixed_gate"]["tasks"] = 2

    with pytest.raises(ValueError, match="do not cover"):
        parse_rq3(record)


def test_parse_rq3_rejects_a_gate_count_above_the_evaluable_count() -> None:
    record = _record()
    record["by_stratum"]["stable_gate"]["gate_evaluable_tasks"] = 4

    with pytest.raises(ValueError, match="exceeds its denominator"):
        parse_rq3(record)


def test_render_rq3_writes_a_pdf(tmp_path: Path) -> None:
    output = tmp_path / "rq3-repeat-results.pdf"

    render_rq3(parse_rq3(_record()), output)

    assert output.read_bytes().startswith(b"%PDF")


def test_figure_rq3_uses_the_focused_result_record_by_default() -> None:
    args = _parser().parse_args(["figure-rq3", "--output", "result.pdf"])

    assert args.results == Path("paper/records/rq3-repeat-results.json")
