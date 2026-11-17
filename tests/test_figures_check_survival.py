from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("matplotlib")

from data_analysis import figures  # noqa: E402
from data_analysis.figures import (  # noqa: E402
    AGENT_STYLES,
    CheckSurvivalSeries,
    FULL_AGENT_LABELS,
    parse_check_survival,
    parse_repeat_robustness,
    render_check_survival,
    render_repeat_robustness,
)


def _record() -> dict[str, object]:
    return {
        "runs": [
            {
                "model": model,
                "task": "task-a",
                "seed": seed,
                "official_pass": True,
                "checks": {
                    "package_build": "pass",
                    "execution": "pass",
                    "multiple_state": "pass",
                    "required_behavior": "pass",
                    "extra_behavior": "pass",
                },
            }
            for model in AGENT_STYLES
            for seed in (1, 2, 3)
        ]
    }


def test_parse_check_survival_reports_each_agent() -> None:
    series = parse_check_survival(_record())

    assert [record.name for record in series] == list(AGENT_STYLES)
    assert all(record.rates == (100.0,) * 6 for record in series)


def test_check_survival_legend_names_each_model_and_harness() -> None:
    assert FULL_AGENT_LABELS == {
        "claude-opus-5": "Claude Code + Opus 5",
        "claude-sonnet-5": "Claude Code + Sonnet 5",
        "gpt-5.6-sol": "Codex + GPT-5.6 Sol",
        "gpt-5.6-terra": "Codex + GPT-5.6 Terra",
        "zai-coding-plan/glm-5.3": "OpenCode + GLM-5.3",
    }


def test_check_survival_excludes_an_evaluator_error() -> None:
    payload = _record()
    payload["runs"][0]["eligible_for_official_score"] = False
    payload["runs"][0]["official_pass"] = False
    payload["runs"][0]["checks"] = {}

    series = parse_check_survival(payload)

    assert series[0].rates == (100.0,) * 6


def test_check_survival_requires_three_attempts_per_task() -> None:
    payload = _record()
    payload["runs"].pop()

    with pytest.raises(ValueError, match="three attempts"):
        parse_check_survival(payload)


def test_render_check_survival_writes_a_pdf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "check-survival.pdf"
    rates = (90, 80, 70, 65, 55, 50)
    save_figure = figures._save

    def save(figure: figures.plt.Figure, output: Path, title: str) -> None:
        limits = [axis.get_ylim() for axis in figure.axes]
        assert all(any(low <= rate <= high for low, high in limits) for rate in rates)
        save_figure(figure, output, title)

    monkeypatch.setattr(figures, "_save", save)
    render_check_survival(
        [CheckSurvivalSeries("gpt-5.6-sol", rates)],
        output,
        draft_claude=True,
    )

    assert output.read_bytes().startswith(b"%PDF")


def test_parse_repeat_robustness_counts_attempt_groups() -> None:
    rows = []
    for model in AGENT_STYLES:
        for seed in (1, 2, 3):
            row = dict(_record()["runs"][0])
            row["model"] = model
            row["task"] = "task-a"
            row["seed"] = seed
            row["official_pass"] = seed == 3
            if seed != 3:
                row["checks"] = {
                    **row["checks"],
                    "required_behavior": "behavior_mismatch",
                }
            rows.append(row)

    series = parse_repeat_robustness({"runs": rows})

    assert all(record.multiplicity == (0, 1, 0, 0) for record in series)


def test_repeat_robustness_keeps_every_planned_group() -> None:
    payload = _record()
    payload["runs"][0]["eligible_for_official_score"] = False

    series = parse_repeat_robustness(payload)

    assert "claude-opus-5" in {record.name for record in series}


def test_render_repeat_robustness_writes_a_pdf(tmp_path: Path) -> None:
    rows = []
    for model in AGENT_STYLES:
        for task in ("task-a", "task-b"):
            for seed in (1, 2, 3):
                row = dict(_record()["runs"][0])
                row["model"] = model
                row["task"] = task
                row["seed"] = seed
                row["official_pass"] = task == "task-a"
                if task == "task-b":
                    row["checks"] = {
                        **row["checks"],
                        "required_behavior": "behavior_mismatch",
                    }
                rows.append(row)
    output = tmp_path / "repeat-robustness.pdf"

    render_repeat_robustness(
        parse_repeat_robustness({"runs": rows}),
        output,
        draft_claude=True,
    )

    assert output.read_bytes().startswith(b"%PDF")


def test_repeat_robustness_requires_one_task_set() -> None:
    payload = _record()
    payload["runs"][-1]["task"] = "task-b"

    with pytest.raises(ValueError, match="three attempts|same task set"):
        parse_repeat_robustness(payload)


def test_repeat_robustness_renders_no_zero_pass_groups(tmp_path: Path) -> None:
    output = tmp_path / "all-pass.pdf"

    render_repeat_robustness(
        parse_repeat_robustness(_record()),
        output,
    )

    assert output.read_bytes().startswith(b"%PDF")
