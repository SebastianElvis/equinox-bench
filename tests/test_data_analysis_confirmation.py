from __future__ import annotations

import json
from pathlib import Path

import pytest

from data_analysis.confirmation import (
    analyze_confirmation,
    outcome_class,
    plan_confirmation,
)

CHECKS = (
    "package_build",
    "execution",
    "multiple_state",
    "required_behavior",
    "extra_behavior",
)

def _run(task: str, seed: int, outcome: str) -> dict[str, object]:
    checks = dict.fromkeys(CHECKS, "pass")
    passed = outcome == "pass"
    if outcome in checks:
        checks[outcome] = "fail"
    return {
        "agent": "codex",
        "budget_compliant": True,
        "category": "consensus_smr" if task != "mixed" else "weak_memory",
        "checks": checks,
        "eligible_for_official_score": True,
        "evaluator_error": None,
        "model": "gpt-5.6-sol",
        "official_pass": passed,
        "reasoning_effort": "max",
        "seed": seed,
        "submission_valid": True,
        "task": task,
        "task_digest": f"sha256:{task}",
    }


def _baseline() -> dict[str, object]:
    runs = []
    for task, outcomes in (
        ("stable-a", ["required_behavior"] * 3),
        ("stable-b", ["execution"] * 3),
        ("mixed", ["execution", "required_behavior", "execution"]),
        ("passed", ["pass", "required_behavior", "required_behavior"]),
    ):
        runs.extend(
            _run(task, seed, outcome) for seed, outcome in enumerate(outcomes, start=1)
        )
    return {
        "schema_version": "1.1",
        "kind": "scored_evaluation_run_records",
        "run_count": len(runs),
        "runs": runs,
    }


def _confirmation(runs: list[dict[str, object]]) -> dict[str, object]:
    return {
        "schema_version": "1.1",
        "kind": "scored_evaluation_run_records",
        "run_count": len(runs),
        "runs": runs,
    }


def test_outcome_class_reads_both_behavior_checks() -> None:
    row = _run("task", 1, "pass")
    checks = row["checks"]

    checks["extra_behavior"] = "fail"
    assert outcome_class(row) == "extra-behavior check fails"

    checks["required_behavior"] = "fail"
    assert outcome_class(row) == "both behavior checks fail"

    checks["extra_behavior"] = "pass"
    assert outcome_class(row) == "required-behavior check fails"


def test_plan_selects_zero_pass_strata() -> None:
    plan = plan_confirmation(
        _baseline(),
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
        selection_seed=7,
    )

    assert plan["task_ids"] == ["mixed", "stable-a", "stable-b"]
    assert plan["confirmation_seeds"] == [4, 5, 6]
    assert plan["expected_run_count"] == 9
    assert plan["population"] == {
        "zero_pass_tasks": 3,
        "stable_gate_tasks": 2,
        "mixed_gate_tasks": 1,
    }


def test_results_measure_failure_and_gate_repetition() -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = _confirmation(
        [
            *(_run("stable-a", seed, "required_behavior") for seed in (4, 5, 6)),
            _run("stable-b", 4, "execution"),
            _run("stable-b", 5, "pass"),
            _run("stable-b", 6, "execution"),
            *(_run("mixed", seed, "execution") for seed in (4, 5, 6)),
        ]
    )

    result = analyze_confirmation(
        plan,
        baseline,
        confirmation,
        plan_sha256="plan",
        baseline_sha256="baseline",
        confirmation_sha256="confirmation",
    )

    assert result["overall"]["repeated_failure_tasks"] == 2
    assert result["overall"]["recovered_tasks"] == 1
    assert result["overall"]["recovery_curve"] == [
        {"attempt": 1, "seed": 4, "recovered_tasks": 0},
        {"attempt": 2, "seed": 5, "recovered_tasks": 1},
        {"attempt": 3, "seed": 6, "recovered_tasks": 1},
    ]
    assert result["by_stratum"]["stable_gate"]["repeated_original_gate_tasks"] == 2
    assert result["by_stratum"]["mixed_gate"]["converged_gate_tasks"] == 1
    assert result["by_stratum"]["stable_gate"]["gate_evaluable_tasks"] == 2
    assert result["by_stratum"]["mixed_gate"]["gate_evaluable_tasks"] == 1


def test_gate_repetition_uses_failed_attempts_after_recovery() -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = _confirmation(
        [
            _run(task, seed, "pass" if seed == 5 else "execution")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    )

    result = analyze_confirmation(
        plan,
        baseline,
        confirmation,
        plan_sha256="plan",
        baseline_sha256="baseline",
        confirmation_sha256="confirmation",
    )

    mixed = next(task for task in result["tasks"] if task["task"] == "mixed")
    assert mixed["converged_gate"]
    assert result["overall"]["unanimous_confirmation_gate_tasks"] == 3


def test_one_failure_is_not_gate_repetition() -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = _confirmation(
        [
            _run(task, seed, "execution" if seed == 4 else "pass")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    )

    result = analyze_confirmation(
        plan,
        baseline,
        confirmation,
        plan_sha256="plan",
        baseline_sha256="baseline",
        confirmation_sha256="confirmation",
    )

    assert result["overall"]["unanimous_confirmation_gate_tasks"] == 0
    assert result["overall"]["gate_evaluable_tasks"] == 0
    assert not any(task["converged_gate"] for task in result["tasks"])


def test_results_reject_changed_task_identity() -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = _confirmation(
        [
            _run(task, seed, "execution")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    )
    confirmation["runs"][0]["task_digest"] = "sha256:changed"

    with pytest.raises(ValueError, match="confirmation task digest changed"):
        analyze_confirmation(
            plan,
            baseline,
            confirmation,
            plan_sha256="plan",
            baseline_sha256="baseline",
            confirmation_sha256="confirmation",
        )


def test_results_count_a_missing_bound_task_digest() -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
        confirmation_task_digests={
            task: f"sha256:{task}" for task in ("stable-a", "stable-b", "mixed")
        },
    )
    confirmation = _confirmation(
        [
            _run(task, seed, "execution")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    )
    del confirmation["runs"][0]["task_digest"]
    confirmation["runs"][0]["submission_error"] = "submission validation error"

    result = analyze_confirmation(
        plan,
        baseline,
        confirmation,
        plan_sha256="plan",
        baseline_sha256="baseline",
        confirmation_sha256="confirmation",
    )

    assert result["unverified_task_digest_attempts"] == 1


@pytest.mark.parametrize(
    "field",
    ["selected_task_count", "confirmation_attempts", "expected_run_count"],
)
def test_results_reject_an_incorrect_plan_count(field: str) -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    plan[field] += 1
    confirmation = _confirmation(
        [
            _run(task, seed, "execution")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    )

    with pytest.raises(ValueError, match="plan .* count is incorrect"):
        analyze_confirmation(
            plan,
            baseline,
            confirmation,
            plan_sha256="plan",
            baseline_sha256="baseline",
            confirmation_sha256="confirmation",
        )


@pytest.mark.parametrize(
    ("target", "field", "value", "message"),
    [
        ("plan", "schema_version", "2.0", "plan schema version"),
        ("plan", "kind", "other", "experiment plan"),
        ("plan", "status", "draft", "plan is not frozen"),
        ("baseline", "schema_version", "1.0", "baseline schema version"),
        ("baseline", "kind", "other", "baseline has an incorrect kind"),
        ("confirmation", "schema_version", "1.0", "confirmation schema version"),
        ("confirmation", "kind", "other", "confirmation has an incorrect kind"),
    ],
)
def test_results_reject_unsupported_record_contracts(
    target: str, field: str, value: str, message: str
) -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = _confirmation(
        [
            _run(task, seed, "execution")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    )
    records = {"plan": plan, "baseline": baseline, "confirmation": confirmation}
    records[target][field] = value

    with pytest.raises(ValueError, match=message):
        analyze_confirmation(
            plan,
            baseline,
            confirmation,
            plan_sha256="plan",
            baseline_sha256="baseline",
            confirmation_sha256="confirmation",
        )


def test_plan_rejects_a_baseline_attempt_without_a_verdict() -> None:
    baseline = _baseline()
    baseline["runs"][0]["checks"] = None

    with pytest.raises(TypeError, match="baseline attempt has no verdict"):
        plan_confirmation(
            baseline,
            baseline_sha256="baseline",
            stable_tasks=2,
            mixed_tasks=1,
        )


def test_results_reject_an_incomplete_confirmation() -> None:
    baseline = _baseline()
    plan = plan_confirmation(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = _confirmation(
        [
            _run(task, seed, "execution")
            for task in plan["task_ids"]
            for seed in (4, 5)
        ]
    )

    with pytest.raises(ValueError, match="confirmation attempts are incomplete"):
        analyze_confirmation(
            plan,
            baseline,
            confirmation,
            plan_sha256="plan",
            baseline_sha256="baseline",
            confirmation_sha256="confirmation",
        )


def test_plan_cli_selects_tasks_with_a_passing_positive_control(
    tmp_path: Path,
) -> None:
    from data_analysis.cli import main

    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps(_baseline()), encoding="utf-8")
    controls = tmp_path / "controls.json"
    controls.write_text(
        json.dumps(
            {
                "records": [
                    {"task": "stable-a", "behavior_pass": True},
                    {"task": "stable-b", "behavior_pass": None},
                    {"task": "mixed", "behavior_pass": True},
                ]
            }
        ),
        encoding="utf-8",
    )
    for task in ("stable-a", "stable-b", "mixed"):
        (tmp_path / "dataset/tasks" / task).mkdir(parents=True)
        (tmp_path / "dataset/tasks" / task / "prompt.md").write_text(task)
    output = tmp_path / "plan.json"

    assert (
        main(
            [
                "confirmation-plan",
                "--baseline", str(baseline),
                "--positive-controls", str(controls),
                "--dataset-root", str(tmp_path / "dataset"),
                "--stable-tasks", "1",
                "--mixed-tasks", "1",
                "--output", str(output),
            ]
        )
        == 0
    )
    plan = json.loads(output.read_text(encoding="utf-8"))
    assert plan["task_ids"] == ["mixed", "stable-a"]
    assert plan["eligibility"]["positive_control"] == "behavior_pass"
    assert set(plan["confirmation_task_digests"]) == {"mixed", "stable-a"}


def test_plan_pins_an_explicit_cli_version_over_a_mixed_baseline() -> None:
    baseline = _baseline()
    for index, row in enumerate(baseline["runs"]):
        row["cli_version"] = f"codex-cli 0.{index % 2}"

    with pytest.raises(ValueError, match="multiple cli_version"):
        plan_confirmation(
            baseline, baseline_sha256="b", stable_tasks=2, mixed_tasks=1,
            confirmation_attempts=3, selection_seed=7,
        )
    plan = plan_confirmation(
        baseline, baseline_sha256="b", stable_tasks=2, mixed_tasks=1,
        confirmation_attempts=3, selection_seed=7, cli_version="codex-cli 9",
    )

    assert plan["configuration"]["cli_version"] == "codex-cli 9"
