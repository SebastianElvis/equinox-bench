from __future__ import annotations

from typing import Any

import pytest

from tla_agent_bench.evaluator import Check
from tla_agent_bench.report.insights import (
    STRATEGY_FEATURES,
    analyze_agent_behavior,
)


def _checks(*failed: Check) -> dict[str, str]:
    return {
        check.value: "fail" if check in failed else "pass"
        for check in Check
    }


def _run(
    seed: int,
    *,
    passed: bool,
    checks: dict[str, str],
    model: str = "model-a",
    submission_valid: bool = True,
    budget_compliant: bool = True,
) -> dict[str, Any]:
    return {
        "agent": "codex",
        "model": model,
        "task": "task-a",
        "seed": seed,
        "official_pass": passed,
        "budget_compliant": budget_compliant,
        "submission_valid": submission_valid,
        "tokens_used": seed * 100,
        "tool_calls": seed * 10,
        "duration_seconds": seed * 5,
        "checks": checks,
    }


def _process(
    seed: int,
    *,
    failure_signature: str,
    tlc_calls: int,
    model: str = "model-a",
) -> dict[str, Any]:
    return {
        "agent": "codex",
        "model": model,
        "task": "task-a",
        "seed": seed,
        "failure_signature": failure_signature,
        "trace_complete": True,
        **{name: 0 for name in STRATEGY_FEATURES},
        "tlc_calls": tlc_calls,
    }


def test_agent_behavior_insights_separate_failure_axes() -> None:
    runs = {
        "runs": [
            _run(1, passed=True, checks=_checks()),
            _run(
                2,
                passed=False,
                checks=_checks(Check.EXTRA_BEHAVIOR),
            ),
            _run(
                3,
                passed=False,
                checks={},
                submission_valid=False,
            ),
            _run(
                4,
                passed=False,
                checks=_checks(
                    Check.PACKAGE_BUILD,
                    Check.EXECUTION,
                    Check.MULTIPLE_STATE,
                    Check.REQUIRED_BEHAVIOR,
                    Check.EXTRA_BEHAVIOR,
                ),
                model="model-b",
            ),
        ]
    }
    process = {
        "run_records": [
            _process(
                1,
                failure_signature="passed_every_check",
                tlc_calls=2,
            ),
            _process(
                2,
                failure_signature="extra_behavior",
                tlc_calls=1,
            ),
            _process(
                3,
                failure_signature="no_check_reached",
                tlc_calls=0,
            ),
            _process(
                4,
                failure_signature=(
                    "package_build__execution__multiple_state__"
                    "required_behavior__extra_behavior"
                ),
                tlc_calls=1,
                model="model-b",
            ),
        ]
    }
    runs["runs"][0]["private_path"] = "/private/work/SecretProbe.tla"
    process["run_records"][0]["raw_command"] = "private-command-fragment"

    result = analyze_agent_behavior(runs, process)

    assert result["run_count"] == 4
    overall = result["overall"]
    assert overall["official_passes"] == 1
    assert overall["submission_invalid_runs"] == 1
    assert overall["behavior_direction"] == {
        "admitted_extra_behavior": 1,
        "behavior_agreement": 1,
        "no_behavior_result": 2,
    }
    stages = overall["check_attrition"]["stages"]
    assert stages[0] == {
        "check": "package_build",
        "surviving_runs": 2,
        "survival_rate": 0.5,
        "newly_rejected_runs": 2,
    }
    assert stages[-1]["surviving_runs"] == 1
    tlc = result["strategy_associations"]["overall"]["tlc_calls"]
    assert tlc["present_runs"] == 3
    assert tlc["present_pass_rate"] == 1 / 3
    assert tlc["absent_pass_rate"] == 0.0
    assert tlc["median_count_in_passed_runs"] == 2.0
    assert tlc["median_count_in_failed_runs"] == 1.0
    attempts = result["attempt_consistency"]
    assert attempts["expected_attempts"] == 3
    assert attempts["complete_groups"] == 1
    assert attempts["pass_count_distribution"] == {
        "0": 0,
        "1": 1,
        "2": 0,
        "3": 0,
    }
    assert attempts["mixed_groups"] == [
        {
            "model": "model-a",
            "task": "task-a",
            "passes": 1,
            "passed_seeds": [1],
        }
    ]
    encoded = str(result)
    assert "/private/work/SecretProbe.tla" not in encoded
    assert "private-command-fragment" not in encoded


def test_agent_behavior_insights_measure_both_behavior_gates() -> None:
    """The two directions share one input set, so neither hides the other.

    The ladder counts the extra-behavior direction only over the runs that
    already passed the required-behavior direction, and it therefore reports
    one rejection here. The gate view applies both directions to the same four
    admitted runs and reports two rejections for each direction.
    """

    runs = {
        "runs": [
            _run(1, passed=True, checks=_checks()),
            _run(2, passed=False, checks=_checks(Check.REQUIRED_BEHAVIOR)),
            _run(3, passed=False, checks=_checks(Check.EXTRA_BEHAVIOR)),
            _run(
                4,
                passed=False,
                checks=_checks(
                    Check.REQUIRED_BEHAVIOR, Check.EXTRA_BEHAVIOR
                ),
            ),
            _run(
                5,
                passed=False,
                checks=_checks(Check.EXECUTION, Check.MULTIPLE_STATE),
            ),
        ]
    }
    process = {
        "run_records": [
            _process(seed, failure_signature="signature", tlc_calls=1)
            for seed in range(1, 6)
        ]
    }

    result = analyze_agent_behavior(runs, process)

    stages = result["overall"]["check_attrition"]["stages"]
    assert stages[3]["surviving_runs"] == 2
    assert stages[4]["newly_rejected_runs"] == 1
    gates = result["overall"]["behavior_gates"]
    assert gates["eligible_runs"] == 5
    assert gates["admitted_runs"] == 4
    assert gates["required_behavior_passes"] == 2
    assert gates["extra_behavior_passes"] == 2
    assert gates["trace_equivalence_passes"] == 1
    assert gates["admitted_extra_behavior"] == 1
    assert gates["omitted_source_behavior"] == 1
    assert gates["one_direction_only"] == 2
    assert gates["bidirectional_behavior_disagreement"] == 1
    assert gates["trace_equivalence_rate"] == 0.25
    assert gates["direction_association"] == 0.0


def test_agent_behavior_insights_exclude_an_incomplete_process_trace() -> None:
    runs = {
        "runs": [
            _run(1, passed=True, checks=_checks()),
            _run(2, passed=False, checks=_checks(Check.EXTRA_BEHAVIOR)),
        ]
    }
    complete = _process(
        1,
        failure_signature="passed_every_check",
        tlc_calls=1,
    )
    incomplete = _process(
        2,
        failure_signature="extra_behavior",
        tlc_calls=4,
    )
    incomplete["trace_complete"] = False

    result = analyze_agent_behavior(
        runs, {"run_records": [complete, incomplete]}
    )

    assert result["overall"]["official_passes"] == 1
    assert result["process_trace_coverage"]["overall"] == {
        "runs": 2,
        "complete_traces": 1,
        "excluded_incomplete_traces": 1,
    }
    tlc = result["strategy_associations"]["overall"]["tlc_calls"]
    assert tlc["present_runs"] == 1
    assert tlc["absent_runs"] == 0
    assert tlc["present_pass_rate"] == 1.0


def test_agent_behavior_insights_require_matching_identities() -> None:
    runs = {"runs": [_run(1, passed=True, checks=_checks())]}
    process_record = _process(
        1,
        failure_signature="passed_every_check",
        tlc_calls=1,
    )
    process_record["seed"] = 2

    with pytest.raises(ValueError, match="identities do not match"):
        analyze_agent_behavior(
            runs,
            {"run_records": [process_record]},
        )


def test_agent_behavior_insights_support_one_attempt() -> None:
    runs = {"runs": [_run(1, passed=True, checks=_checks())]}
    process = {
        "run_records": [
            _process(
                1,
                failure_signature="passed_every_check",
                tlc_calls=1,
            )
        ]
    }

    result = analyze_agent_behavior(runs, process, expected_attempts=1)

    assert result["attempt_consistency"] == {
        "expected_attempts": 1,
        "model_task_groups": 1,
        "complete_groups": 1,
        "incomplete_groups": [],
        "pass_count_distribution": {"0": 0, "1": 1},
        "mixed_groups": [],
    }
