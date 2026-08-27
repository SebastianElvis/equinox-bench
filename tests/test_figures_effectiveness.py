from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

from data_analysis import figures  # noqa: E402
from data_analysis.cli import _merge_run_records  # noqa: E402


def _record(eligible: int, passed: int, tokens: float) -> dict[str, object]:
    return {
        "eligible": eligible,
        "passed": passed,
        "rate": passed / eligible,
        "total_tokens": tokens,
        "successful_runs_per_million_tokens": 1_000_000 * passed / tokens,
    }


def _findings() -> dict[str, object]:
    records = {
        "claude-opus-5": _record(30, 9, 2_027_327),
        "claude-sonnet-5": _record(30, 8, 2_542_349),
        "gpt-5.6-sol": _record(30, 10, 3_578_247),
        "gpt-5.6-terra": _record(30, 7, 3_874_652),
    }
    return {
        "all_task_effectiveness_efficiency": {
            "by_model": records,
            "overall": _record(120, 34, 12_022_575),
        }
    }


def test_glm_style_names_the_model_and_harness() -> None:
    assert (
        figures.AGENT_LABELS["zai-coding-plan/glm-5.3"]
        == "GLM-5.3 + OpenCode"
    )
    assert figures.EFFECTIVENESS_LABELS["zai-coding-plan/glm-5.3"] == "GLM-5.3"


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


def test_parse_findings_recomputes_plot_coordinates() -> None:
    points = figures.parse_findings(_findings())

    assert [point.name for point in points] == [
        "claude-opus-5",
        "claude-sonnet-5",
        "gpt-5.6-sol",
        "gpt-5.6-terra",
    ]
    assert points[0].solve_rate_percent == pytest.approx(30.0)
    assert points[0].successful_runs_per_million_tokens == pytest.approx(4.439343)


def test_parse_findings_rejects_an_inconsistent_rate() -> None:
    findings = _findings()
    findings["all_task_effectiveness_efficiency"]["by_model"][
        "claude-opus-5"
    ]["rate"] = 0.5

    with pytest.raises(ValueError, match="inconsistent"):
        figures.parse_findings(findings)


def test_parse_summary_supports_the_legacy_all_task_record() -> None:
    findings = _findings()["all_task_effectiveness_efficiency"]["by_model"]
    summary = {
        "by_agent": {
            name: {
                "eligible": record["eligible"],
                "passed": record["passed"],
                "rate": record["rate"],
                "resources": {
                    "total_tokens": record["total_tokens"],
                    "successful_runs_per_million_tokens": record[
                        "successful_runs_per_million_tokens"
                    ],
                },
            }
            for name, record in findings.items()
        }
    }

    points = figures.parse_summary(summary)

    assert points[0].solve_rate_percent == pytest.approx(30.0)
    assert points[0].successful_runs_per_million_tokens == pytest.approx(4.439343)


def test_parse_runs_plots_pass_at_k_over_tasks() -> None:
    """One model and one task make one group. Efficiency still counts attempts."""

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
    assert points[0].successful_runs_per_million_tokens == pytest.approx(1.0)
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


def test_draft_claude_placeholders_mirror_codex_outcomes() -> None:
    payload = {
        "runs": [
            {
                "model": model,
                "task": "alpha",
                "official_pass": model == "gpt-5.6-sol",
                "tokens_used": 100,
            }
            for model in ("gpt-5.6-sol", "gpt-5.6-terra")
        ]
    }

    draft = figures.add_draft_claude_placeholders(payload)
    rows = draft["runs"]

    assert len(rows) == 4
    assert {row["model"] for row in payload["runs"]} == {
        "gpt-5.6-sol",
        "gpt-5.6-terra",
    }
    assert next(row for row in rows if row["model"] == "claude-opus-5")[
        "official_pass"
    ] is True
    assert next(row for row in rows if row["model"] == "claude-sonnet-5")[
        "official_pass"
    ] is False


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
    points = figures.parse_findings(_findings())
    output = tmp_path / "figure.pdf"

    figures.render_effectiveness(points, output)

    assert output.read_bytes().startswith(b"%PDF")
