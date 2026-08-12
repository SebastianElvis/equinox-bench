from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

from data_analysis import figures  # noqa: E402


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
