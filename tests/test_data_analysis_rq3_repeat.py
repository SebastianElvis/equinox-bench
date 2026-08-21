from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from data_analysis.rq3_repeat import analyze_rq3_repeat, plan_rq3_repeat
from tla_agent_bench.io import directory_digest, sha256_file

CHECKS = (
    "package_build",
    "execution",
    "multiple_state",
    "required_behavior",
    "extra_behavior",
)

REPOSITORY = Path(__file__).resolve().parents[1]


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
    return {"runs": runs}


def test_plan_selects_zero_pass_strata() -> None:
    plan = plan_rq3_repeat(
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
    plan = plan_rq3_repeat(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = {
        "runs": [
            *(_run("stable-a", seed, "required_behavior") for seed in (4, 5, 6)),
            _run("stable-b", 4, "execution"),
            _run("stable-b", 5, "pass"),
            _run("stable-b", 6, "execution"),
            *(_run("mixed", seed, "execution") for seed in (4, 5, 6)),
        ]
    }

    result = analyze_rq3_repeat(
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


def test_gate_repetition_uses_failed_attempts_after_recovery() -> None:
    baseline = _baseline()
    plan = plan_rq3_repeat(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = {
        "runs": [
            _run(task, seed, "pass" if seed == 5 else "execution")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    }

    result = analyze_rq3_repeat(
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
    plan = plan_rq3_repeat(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = {
        "runs": [
            _run(task, seed, "execution" if seed == 4 else "pass")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    }

    result = analyze_rq3_repeat(
        plan,
        baseline,
        confirmation,
        plan_sha256="plan",
        baseline_sha256="baseline",
        confirmation_sha256="confirmation",
    )

    assert result["overall"]["unanimous_confirmation_gate_tasks"] == 0
    assert not any(task["converged_gate"] for task in result["tasks"])


def test_results_reject_changed_task_identity() -> None:
    baseline = _baseline()
    plan = plan_rq3_repeat(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = {
        "runs": [
            _run(task, seed, "execution")
            for task in plan["task_ids"]
            for seed in (4, 5, 6)
        ]
    }
    confirmation["runs"][0]["task_digest"] = "sha256:changed"

    with pytest.raises(ValueError, match="confirmation task digest changed"):
        analyze_rq3_repeat(
            plan,
            baseline,
            confirmation,
            plan_sha256="plan",
            baseline_sha256="baseline",
            confirmation_sha256="confirmation",
        )


def test_results_reject_an_incomplete_confirmation() -> None:
    baseline = _baseline()
    plan = plan_rq3_repeat(
        baseline,
        baseline_sha256="baseline",
        stable_tasks=2,
        mixed_tasks=1,
        confirmation_attempts=3,
    )
    confirmation = {
        "runs": [
            _run(task, seed, "execution")
            for task in plan["task_ids"]
            for seed in (4, 5)
        ]
    }

    with pytest.raises(ValueError, match="confirmation attempts are incomplete"):
        analyze_rq3_repeat(
            plan,
            baseline,
            confirmation,
            plan_sha256="plan",
            baseline_sha256="baseline",
            confirmation_sha256="confirmation",
        )


def test_committed_rq3_plan_matches_the_frozen_baseline() -> None:
    baseline_path = REPOSITORY / "paper/records/clean-evaluation-runs.json"
    plan_path = REPOSITORY / "paper/records/rq3-repeat-plan.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    committed = json.loads(plan_path.read_text(encoding="utf-8"))
    metadata_path = REPOSITORY / "dataset/metadata.yaml"
    metadata = yaml.safe_load(metadata_path.read_text(encoding="utf-8"))
    eligible = {
        str(task["task_id"])
        for task in metadata["tasks"]
        if task["properties"]["bounded_behavior_comparison"]["state"]
        == "satisfied"
    }

    assert set(committed["task_ids"]) <= eligible

    generated = plan_rq3_repeat(
        baseline,
        baseline_sha256=sha256_file(baseline_path),
        stable_tasks=8,
        mixed_tasks=3,
        eligible_task_ids=set(committed["task_ids"]),
        dataset_metadata_sha256=committed["eligibility"]["dataset_metadata_sha256"],
        confirmation_task_digests={
            task: directory_digest(REPOSITORY / "dataset/tasks" / task)
            for task in committed["task_ids"]
        },
        confirmation_evaluator_image=committed["confirmation_evaluator_image"],
        confirmation_evaluator_version="0.1.0",
    )

    assert generated == committed
