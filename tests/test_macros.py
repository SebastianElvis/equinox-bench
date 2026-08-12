from __future__ import annotations

import json
from pathlib import Path

import pytest

from data_analysis.macros import (
    GENERATION_LIMIT_TERMINATIONS,
    MODELS,
    _attempt_groups,
    _feature_group,
    _format_median,
    _leading_model,
    _signed_percentage_gap,
    _task_outcome_counts,
    generate,
)


def _record(name: str) -> dict[str, object]:
    return json.loads((Path("paper/records") / name).read_text(encoding="utf-8"))


def _inputs() -> dict[str, dict[str, object]]:
    summary = _record("clean-evaluation-summary.json")
    findings = _record("clean-task-mix-findings.json")
    if "all_task_effectiveness_efficiency" not in findings:
        findings["all_task_effectiveness_efficiency"] = {
            "overall": {},
            "by_model": {
                model: {
                    "total_tokens": record["resources"]["total_tokens"],
                    "successful_runs_per_million_tokens": record["resources"][
                        "successful_runs_per_million_tokens"
                    ],
                }
                for model, record in summary["by_agent"].items()
            },
        }
    return {
        "audit": _record("clean-evaluation-audit.json"),
        "summary": summary,
        "findings": findings,
        "insights": _record("clean-agent-behavior-insights.json"),
        "runs": _record("clean-evaluation-runs.json"),
        "process": _record("clean-agent-process.json"),
        "structure": _record("clean-candidate-structure.json"),
        "positive_controls": _record("reference-calibration.json"),
        "negative_controls": _record("behavior-control-calibration.json"),
    }


def _pass_at_three_inputs() -> dict[str, dict[str, object]]:
    """Return a complete three-seed campaign fixture.

    The macro generator cross-checks every record against the others, so a
    three-seed fixture has to scale each dependent count with the runs. This
    helper expands old one-seed records. It returns final three-seed records
    without a change.
    """

    inputs = _inputs()
    runs = [dict(row) for row in inputs["runs"]["runs"]]
    attempts = {len(group) for group in _attempt_groups(runs).values()}
    if attempts == {3}:
        return inputs
    if attempts != {1}:
        raise AssertionError(f"expected one or three attempts, got {attempts}")
    expanded = []
    for seed in (1, 2, 3):
        for row in runs:
            copy = dict(row)
            copy["seed"] = seed
            expanded.append(copy)
    inputs["runs"] = {**inputs["runs"], "runs": expanded, "run_count": len(expanded)}

    factor = 3
    audit = dict(inputs["audit"])
    audit["run_count"] = len(expanded)
    audit["evaluator_infrastructure_errors"] = factor * int(
        audit["evaluator_infrastructure_errors"]
    )
    inputs["audit"] = audit

    summary = json.loads(json.dumps(inputs["summary"]))
    overall = summary["overall"]
    overall["passed"] = factor * int(overall["passed"])
    overall["eligible"] = factor * int(overall["eligible"])
    for record in summary["by_agent"].values():
        record["passed"] = factor * int(record["passed"])
        record["eligible"] = factor * int(record["eligible"])
    inputs["summary"] = summary

    process = json.loads(json.dumps(inputs["process"]))
    process["run_records"] = [
        {**row, "seed": seed}
        for seed in (1, 2, 3)
        for row in process["run_records"]
    ]
    inputs["process"] = process

    # The behavior gate counts describe runs, so they scale with the runs. The
    # rates they carry are ratios and stay as they are.
    insights = json.loads(json.dumps(inputs["insights"]))
    counted = (
        "admitted_runs",
        "eligible_runs",
        "admitted_extra_behavior",
        "omitted_source_behavior",
        "bidirectional_behavior_disagreement",
        "required_behavior_passes",
        "extra_behavior_passes",
        "trace_equivalence_passes",
        "one_direction_only",
        "expected_bidirectional_if_independent",
    )
    def _scale(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "behavior_gates" and isinstance(value, dict):
                    for name in counted:
                        if isinstance(value.get(name), int):
                            value[name] = factor * value[name]
                else:
                    _scale(value)
        elif isinstance(node, list):
            for item in node:
                _scale(item)

    _scale(insights)
    inputs["insights"] = insights

    structure = json.loads(json.dumps(inputs["structure"]))
    structure["run_count"] = factor * int(structure["run_count"])
    inputs["structure"] = structure
    return inputs


def test_generate_reports_pass_at_three_over_a_three_seed_campaign() -> None:
    """Every run passes or fails the same way on each seed in this fixture.

    A task therefore solves exactly when its single attempt did, so pass@3
    equals the one-seed task rate and the attempt count reaches the macros.
    """

    inputs = _pass_at_three_inputs()
    rows = inputs["runs"]["runs"]
    groups = _attempt_groups(rows)
    solved = sum(
        any(row.get("official_pass") is True for row in group)
        for group in groups.values()
    )
    text = _macro_values(generate(**inputs))

    assert text["AttemptsPerTask"] == "3"
    assert text["ReportedK"] == "3"
    assert int(text["CampaignRuns"]) == len(rows)
    assert int(text["AttemptGroups"]) == len(groups)
    assert int(text["SolvedAttemptGroups"]) == solved


def _macro_values(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("\\newcommand{\\"):
            continue
        name, _, rest = line[len("\\newcommand{\\") :].partition("}")
        values[name] = rest.strip().removeprefix("{").removesuffix("}")
    return values


def test_generate_creates_the_required_result_macros() -> None:
    inputs = _inputs()
    rows = inputs["runs"]["runs"]
    text = generate(**inputs)
    values = _macro_values(text)

    assert "\\newcommand{\\CampaignRuns}" in text
    assert "\\newcommand{\\OverallPassAtK}" in text
    assert "\\newcommand{\\CanonicalRate}" in text
    assert "\\newcommand{\\SolEfficiency}" in text
    assert "\\newcommand{\\BehaviorCheckFailures}" in text
    assert "\\newcommand{\\PositiveControlsBuilt}" in text
    assert "\\newcommand{\\CompleteProcessTraces}" in text
    for model, prefix in MODELS.items():
        expected = sum(row.get("model") == model for row in rows)
        assert int(values[f"{prefix}Runs"]) == expected
    groups = _attempt_groups(rows)
    solved = sum(
        any(row.get("official_pass") is True for row in group)
        for group in groups.values()
    )
    assert values["OverallPassAtK"] == f"{100 * solved / len(groups):.1f}"
    assert int(values["CompletedGenerationRuns"]) == sum(
        row.get("termination") == "completed" for row in rows
    )
    assert int(values["HardLimitRuns"]) == sum(
        row.get("termination") in GENERATION_LIMIT_TERMINATIONS for row in rows
    )
    assert int(values["BehaviorVerdictFailures"]) == sum(
        int(values[name])
        for name in (
            "BehaviorBothMismatch",
            "BehaviorExtraOnly",
            "BehaviorMissingOnly",
        )
    )
    assert int(values["TotalTokens"].replace(",", "")) == sum(
        int(row["tokens_used"]) for row in rows
    )
    assert "\\newcommand{\\ProtocolFamilies}{11}" in text
    assert "\\ResultPreviewfalse" in text


def test_generate_supports_a_draft_preview() -> None:
    inputs = _inputs()
    inputs["findings"].pop("all_task_effectiveness_efficiency")

    text = generate(**inputs, preview=True)

    assert "\\ResultPreviewtrue" in text
    assert "\\newcommand{\\OpusEfficiency}" in text


def test_generate_reports_evaluator_errors_as_failed_attempts() -> None:
    inputs = _inputs()
    rows = inputs["runs"]["runs"]
    values = _macro_values(generate(**inputs))

    assert int(values["EvaluatorErrors"]) == sum(
        row.get("evaluator_error") is not None for row in rows
    )
    assert int(values["OfficialPasses"]) == sum(
        row.get("official_pass") is True for row in rows
    )


@pytest.mark.parametrize("termination", ["token_limit", "wall_time"])
def test_generate_counts_each_supported_limit_termination(termination: str) -> None:
    inputs = _inputs()
    rows = inputs["runs"]["runs"]
    row = next(row for row in rows if row.get("termination") == "completed")
    row["termination"] = termination

    values = _macro_values(generate(**inputs))

    assert int(values["CompletedGenerationRuns"]) == sum(
        item.get("termination") == "completed" for item in rows
    )
    assert int(values["HardLimitRuns"]) == sum(
        item.get("termination") in GENERATION_LIMIT_TERMINATIONS for item in rows
    )


def test_generate_rejects_an_invalid_audit() -> None:
    inputs = _inputs()
    inputs["audit"]["valid"] = False

    with pytest.raises(ValueError, match="audit is not valid"):
        generate(**inputs)


def test_rq2_feature_rates_use_pass_at_three() -> None:
    rows = [
        {
            "model": model,
            "task": "task-a",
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
