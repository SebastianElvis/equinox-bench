from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

from data_analysis import figures  # noqa: E402
from data_analysis.cli import _merge_run_records  # noqa: E402


def test_glm_style_names_the_model_and_harness() -> None:
    assert (
        figures.AGENT_LABELS["zai-coding-plan/glm-5.3"]
        == "OpenCode + GLM-5.3"
    )


def test_supplemental_runs_join_the_primary_figure_record() -> None:
    combined = _merge_run_records(
        {"kind": "primary", "runs": [{"model": "gpt-5.6-sol"}]},
        {"runs": [{"model": "zai-coding-plan/glm-5.3"}]},
    )

    assert combined == {
        "kind": "primary",
        "runs": [
            {"model": "gpt-5.6-sol"},
            {"model": "zai-coding-plan/glm-5.3"},
        ],
    }


def test_parse_runs_plots_pass_at_k_over_tasks() -> None:
    """One model and one task make one group. Pass@1 counts attempts."""

    rows = []
    for model in figures.AGENT_STYLES:
        rows.extend(
            [
                {
                    "model": model,
                    "task": "alpha",
                    "official_pass": True,
                    "tokens_used": 400_000,
                },
                {
                    "model": model,
                    "task": "beta",
                    "official_pass": None,
                    "tokens_used": 600_000,
                },
            ]
        )

    points = figures.parse_effectiveness_runs({"runs": rows})

    assert points[0].solve_rate_percent == pytest.approx(50.0)
    assert points[0].pass_at_one_percent == pytest.approx(50.0)
    assert points[0].reported_k == 1
    assert points[0].task_count == 2


def test_parse_runs_counts_a_task_solved_on_any_attempt() -> None:
    """Three attempts on one task are one group, solved by one pass."""

    rows = []
    for model in figures.AGENT_STYLES:
        for task, passes in (("alpha", (True, None, None)), ("beta", (None,) * 3)):
            rows.extend(
                {
                    "model": model,
                    "task": task,
                    "official_pass": passed,
                    "tokens_used": 100_000,
                }
                for passed in passes
            )

    points = figures.parse_effectiveness_runs({"runs": rows})

    assert points[0].solve_rate_percent == pytest.approx(50.0)
    assert points[0].reported_k == 3
    assert points[0].task_count == 2


def test_parse_runs_keeps_every_planned_group() -> None:
    rows = []
    for model in figures.AGENT_STYLES:
        for task in ("alpha", "beta"):
            for seed in (1, 2, 3):
                rows.append(
                    {
                        "model": model,
                        "task": task,
                        "seed": seed,
                        "eligible_for_official_score": not (
                            model == "claude-opus-5"
                            and task == "alpha"
                            and seed == 1
                        ),
                        "official_pass": seed == 3,
                        "tokens_used": 100_000,
                    }
                )

    points = figures.parse_effectiveness_runs({"runs": rows})

    assert points[0].task_count == 2
    assert points[1].task_count == 2


def test_parse_runs_accepts_a_codex_only_checkpoint() -> None:
    rows = [
        {
            "model": model,
            "task": task,
            "official_pass": task == "alpha",
            "tokens_used": 100_000,
        }
        for model in ("gpt-5.6-sol", "gpt-5.6-terra")
        for task in ("alpha", "beta")
    ]

    points = figures.parse_effectiveness_runs({"runs": rows})

    assert [point.name for point in points] == ["gpt-5.6-sol", "gpt-5.6-terra"]
    assert all(point.solve_rate_percent == pytest.approx(50.0) for point in points)


def test_overlap_omits_models_that_are_not_in_the_record(tmp_path: Path) -> None:
    payload = {
        "runs": [
            {
                "model": model,
                "task": "alpha",
                "official_pass": True,
            }
            for model in ("gpt-5.6-sol", "gpt-5.6-terra")
        ]
    }
    columns = figures.parse_overlap_runs(payload)

    assert columns[0].models == frozenset({"gpt-5.6-sol", "gpt-5.6-terra"})
    output = tmp_path / "overlap.pdf"
    figures.render_overlap(columns, output)
    assert output.read_bytes().startswith(b"%PDF")


def test_overlap_keeps_a_pass_from_a_planned_group() -> None:
    payload = {
        "runs": [
            {
                "model": model,
                "task": task,
                "seed": seed,
                "eligible_for_official_score": not (
                    model == "claude-opus-5"
                    and task == "incomplete"
                    and seed == 3
                ),
                "official_pass": task == "complete" or seed == 1,
            }
            for model in figures.AGENT_STYLES
            for task in ("complete", "incomplete")
            for seed in (1, 2, 3)
        ]
    }

    columns = figures.parse_overlap_runs(payload)

    incomplete = next(column for column in columns if column.task == "incomplete")
    assert "claude-opus-5" in incomplete.passers


def test_parse_runs_requires_the_same_task_set_for_each_model() -> None:
    rows = [
        {
            "model": model,
            "task": task,
            "official_pass": False,
            "tokens_used": 100,
        }
        for model in figures.AGENT_STYLES
        for task in (
            ("alpha", "beta")
            if model != "gpt-5.6-terra"
            else ("alpha", "gamma")
        )
    ]

    with pytest.raises(ValueError, match="same task set"):
        figures.parse_effectiveness_runs({"runs": rows})


def test_render_figure_writes_a_pdf(tmp_path: Path) -> None:
    rows = [
        {"model": model, "task": "alpha", "official_pass": True}
        for model in figures.AGENT_STYLES
    ]
    output = tmp_path / "figure.pdf"

    figures.render_effectiveness(figures.parse_effectiveness_runs({"runs": rows}), output)

    assert output.read_bytes().startswith(b"%PDF")


def test_failure_endings_split_failures_by_the_first_failed_check() -> None:
    passed = dict.fromkeys(
        ("package_build", "execution", "multiple_state", "required_behavior", "extra_behavior"),
        "pass",
    )
    rows = [
        {"model": "gpt-5.6-sol", "termination": "completed",
         "checks": {**passed, "extra_behavior": "fail"}},
        {"model": "gpt-5.6-sol", "termination": "completed",
         "checks": {**passed, "execution": "fail", "multiple_state": "fail"}},
        {"model": "gpt-5.6-sol", "termination": "completed",
         "checks": {**passed, "package_build": "fail"}},
        {"model": "gpt-5.6-sol", "termination": "wall_time_limit",
         "checks": {**passed, "package_build": "fail"}},
        {"model": "gpt-5.6-sol", "termination": "completed", "checks": passed},
    ]

    (series,) = figures.parse_failure_endings({"runs": rows})

    assert (series.behavior, series.execution, series.build, series.limit) == (1, 1, 1, 1)
