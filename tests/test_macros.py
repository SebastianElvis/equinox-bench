from __future__ import annotations

from pathlib import Path

import pytest

from data_analysis.macros import (
    MODELS,
    _attempt_groups,
    _complete_attempt_groups,
    _feature_group,
    _format_median,
    _leading_model,
    _signed_percentage_gap,
    _task_outcome_counts,
)
from data_analysis.repeat import parse_repeat_robustness


def test_rq2_feature_rates_use_pass_at_three() -> None:
    rows = [
        {
            "model": model,
            "task": "task-a",
            "seed": seed,
            "official_pass": model == "claude-opus-5" and seed == 3,
        }
        for model in MODELS
        for seed in (1, 2, 3)
    ]
    record = _feature_group(
        rows=rows,
        features={"task-a": {"selected": True}},
        predicate=lambda feature: feature["selected"] is True,
    )

    assert record["runs"] == 12
    assert record["passes"] == 1
    assert record["groups"] == 4
    assert record["solved"] == 1
    assert record["rate"] == 0.25


def test_pass_at_three_keeps_a_planned_group_with_an_evaluator_error() -> None:
    rows = [
        {
            "model": "claude-opus-5",
            "task": "task-a",
            "seed": seed,
            "eligible_for_official_score": seed != 2,
        }
        for seed in (1, 2, 3)
    ]

    groups = _complete_attempt_groups(rows, 3)

    assert len(groups["claude-opus-5", "task-a"]) == 3


def test_rq2_gaps_preserve_direction() -> None:
    assert _signed_percentage_gap(0.15, 0.35) == pytest.approx(-20.0)
    assert _signed_percentage_gap(0.60, 0.20) == pytest.approx(40.0)


def test_rq2_leader_comes_from_pass_at_three() -> None:
    rows = [
        {
            "model": model,
            "task": task,
            "official_pass": model == "gpt-5.6-terra" and seed == 3,
        }
        for model in MODELS
        for task in ("task-a", "task-b")
        for seed in (1, 2, 3)
    ]

    assert _leading_model(_attempt_groups(rows)) == ("gpt-5.6-terra", 1)


def test_rq2_task_counts_use_configuration_outcomes() -> None:
    rows = [
        {
            "model": model,
            "task": task,
            "official_pass": (
                task == "all" and seed == 1
            )
            or (
                task == "some"
                and model == "claude-opus-5"
                and seed == 1
            ),
        }
        for task in ("all", "some", "none")
        for model in MODELS
        for seed in (1, 2, 3)
    ]

    assert _task_outcome_counts(
        _attempt_groups(rows), {"all", "some", "none"}
    ) == (1, 1, 1)


def test_the_final_paper_build_rejects_preview_macros() -> None:
    makefile = Path("paper/Makefile").read_text(encoding="utf-8")
    main = Path("paper/main.tex").read_text(encoding="utf-8")

    macro_rule = makefile.split("$(RESULT_MACROS):", 1)[1].split("\n\n", 1)[0]
    assert "--preview" not in macro_rule
    assert "||" not in macro_rule
    assert "-halt-on-error" in makefile
    assert r"\ifResultPreview" in main
    assert r"\PackageError{equinox}" in main


def test_an_empty_result_group_has_no_median() -> None:
    assert _format_median([], "tool_timeout_events") == "not applicable"


def test_repeat_metrics_use_the_same_public_run_rows() -> None:
    rows = []
    for model in MODELS:
        for task in ("stable", "mixed"):
            for seed in (1, 2, 3):
                rows.append(
                    {
                        "model": model,
                        "task": task,
                        "seed": seed,
                        "official_pass": task == "mixed" and seed == 3,
                        "submission_valid": True,
                        "evaluator_error": None,
                        "checks": {
                            "package_build": "pass",
                            "execution": "pass",
                            "multiple_state": "pass",
                            "required_behavior": (
                                "pass" if task == "mixed" and seed == 3 else "fail"
                            ),
                            "extra_behavior": (
                                "pass" if task == "mixed" and seed == 3 else "fail"
                            ),
                        },
                        "budget_compliant": True,
                    }
                )

    series = parse_repeat_robustness({"runs": rows}, tuple(MODELS))

    assert all(record.multiplicity == (1, 1, 0, 0) for record in series)
    assert all(record.stable_zero_pass == 1 for record in series)
