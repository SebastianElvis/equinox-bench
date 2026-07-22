import json
from pathlib import Path

from tla_agent_bench.cli import main
from tla_agent_bench.simple_milestone import SIMPLE_GATES, score_simple_milestone


def write_run(
    root: Path,
    run_id: str,
    *,
    termination: str = "completed",
    submission: bool = True,
    gates: dict[str, bool | None] | None = None,
    diagnostic: bool = True,
    diagnostic_error: str | None = None,
    trajectory: str = "{}\n",
    gate_diagnostics: dict[str, object] | None = None,
) -> Path:
    run_root = root / run_id
    submission_root = run_root / "workspace/submission"
    submission_root.mkdir(parents=True)
    if submission:
        (submission_root / "Solution.tla").write_text(
            "---- MODULE Solution ----\n====\n", encoding="utf-8"
        )
    (run_root / "trajectory.jsonl").write_text(trajectory, encoding="utf-8")
    all_pass = {name: True for name in SIMPLE_GATES}
    selected_gates = gates if gates is not None else all_pass
    conditional_diagnostics = (
        gate_diagnostics
        if gate_diagnostics is not None
        else {
            name: {
                "available": True,
                "passed": selected_gates.get(name),
                "reason": None,
            }
            for name in ("required_api", "required_action_reachability")
        }
    )
    payload = {
        "run_id": run_id,
        "task_id": run_id.split("-seed", 1)[0],
        "termination_reason": termination,
        "workspace": "workspace",
        "trajectory": "trajectory.jsonl",
        "diagnostic": (
            {
                "diagnostic_only": True,
                "diagnostic_passed": True,
                "gates": selected_gates,
                **conditional_diagnostics,
            }
            if diagnostic
            else None
        ),
        "diagnostic_error": diagnostic_error,
    }
    path = run_root / "run.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_score_requires_submission_and_every_simple_gate(tmp_path: Path) -> None:
    write_run(tmp_path, "pass-seed1")
    write_run(
        tmp_path,
        "resource-seed1",
        termination="token_limit",
        submission=False,
        diagnostic=False,
    )
    failed_gates = {name: True for name in SIMPLE_GATES}
    failed_gates["required_action_reachability"] = False
    write_run(tmp_path, "package-seed1", gates=failed_gates)
    report = score_simple_milestone(tmp_path)

    assert report.numerator == 1
    assert report.denominator == 3
    assert report.failed_slots == 2
    assert report.pass_rate == 1 / 3
    assert report.under_40_percent is True
    assert {slot.run_id: slot.reason_code for slot in report.slots} == {
        "package-seed1": "one_or_more_simple_gates_failed",
        "pass-seed1": "submission_and_all_simple_gates_pass",
        "resource-seed1": "resource_limit_without_passing_submission",
    }


def test_missing_observable_interface_makes_conditional_gates_not_applicable(
    tmp_path: Path,
) -> None:
    gates = {name: True for name in SIMPLE_GATES}
    gates["required_api"] = None
    gates["required_action_reachability"] = None
    unavailable = {
        name: {
            "available": False,
            "passed": None,
            "reason": "observable_interface_missing",
        }
        for name in ("required_api", "required_action_reachability")
    }
    write_run(
        tmp_path,
        "no-interface-seed1",
        gates=gates,
        gate_diagnostics=unavailable,
    )

    report = score_simple_milestone(tmp_path)

    assert report.numerator == 1
    assert report.denominator == 1
    assert report.slots[0].classification == "pass"
    assert report.slots[0].gates["required_api"] == "not_applicable"
    assert (
        report.slots[0].gates["required_action_reachability"]
        == "not_applicable"
    )


def test_available_conditional_gate_with_null_result_is_excluded(
    tmp_path: Path,
) -> None:
    gates = {name: True for name in SIMPLE_GATES}
    gates["required_api"] = None
    write_run(tmp_path, "inconsistent-seed1", gates=gates)

    report = score_simple_milestone(tmp_path)

    assert report.denominator == 0
    assert report.excluded_slots == ["inconsistent-seed1"]
    assert report.slots[0].reason_code == "evaluator_gate_applicability_error"
    assert report.slots[0].rerun_required is True


def test_no_declared_actions_makes_reachability_not_applicable(
    tmp_path: Path,
) -> None:
    gates = {name: True for name in SIMPLE_GATES}
    gates["required_action_reachability"] = None
    write_run(
        tmp_path,
        "no-actions-seed1",
        gates=gates,
        gate_diagnostics={
            "required_api": {
                "available": True,
                "passed": True,
                "reason": None,
            },
            "required_action_reachability": {
                "available": True,
                "passed": None,
                "reason": "no_required_actions_declared",
                "required_actions": [],
            },
        },
    )

    report = score_simple_milestone(tmp_path)

    assert report.numerator == 1
    assert report.denominator == 1
    assert report.slots[0].classification == "pass"
    assert (
        report.slots[0].gates["required_action_reachability"]
        == "not_applicable"
    )


def test_failed_execution_keeps_slot_as_failure_when_reachability_cannot_run(
    tmp_path: Path,
) -> None:
    gates = {name: True for name in SIMPLE_GATES}
    gates["execution"] = False
    gates["required_action_reachability"] = None
    write_run(
        tmp_path,
        "execution-failed-seed1",
        gates=gates,
        gate_diagnostics={
            "required_api": {
                "available": True,
                "passed": True,
                "reason": None,
            },
            "required_action_reachability": {
                "available": True,
                "passed": None,
                "reason": "no_successful_tlc_run",
            },
        },
    )

    report = score_simple_milestone(tmp_path)

    assert report.denominator == 1
    assert report.failed_slots == 1
    assert report.slots[0].classification == "fail"
    assert report.slots[0].reason_code == "one_or_more_simple_gates_failed"
    assert (
        report.slots[0].gates["required_action_reachability"]
        == "not_applicable"
    )


def test_failed_required_api_keeps_slot_as_failure_when_reachability_cannot_run(
    tmp_path: Path,
) -> None:
    gates = {name: True for name in SIMPLE_GATES}
    gates["required_api"] = False
    gates["required_action_reachability"] = None
    write_run(
        tmp_path,
        "api-failed-seed1",
        gates=gates,
        gate_diagnostics={
            "required_api": {
                "available": True,
                "passed": False,
                "reason": None,
            },
            "required_action_reachability": {
                "available": True,
                "passed": None,
                "reason": "required_api_failed",
            },
        },
    )

    report = score_simple_milestone(tmp_path)

    assert report.denominator == 1
    assert report.failed_slots == 1
    assert report.slots[0].classification == "fail"
    assert report.slots[0].reason_code == "one_or_more_simple_gates_failed"
    assert (
        report.slots[0].gates["required_action_reachability"]
        == "not_applicable"
    )


def test_missing_conditional_availability_evidence_is_excluded(
    tmp_path: Path,
) -> None:
    write_run(
        tmp_path,
        "missing-evidence-seed1",
        gate_diagnostics={
            "required_action_reachability": {
                "available": True,
                "passed": True,
                "reason": None,
            }
        },
    )

    report = score_simple_milestone(tmp_path)

    assert report.denominator == 0
    assert report.excluded_slots == ["missing-evidence-seed1"]
    assert report.slots[0].reason_code == "evaluator_gate_applicability_error"


def test_missing_submission_remains_failure_when_gate_evidence_is_missing(
    tmp_path: Path,
) -> None:
    write_run(
        tmp_path,
        "missing-submission-seed1",
        submission=False,
        gate_diagnostics={},
    )

    report = score_simple_milestone(tmp_path)

    assert report.denominator == 1
    assert report.failed_slots == 1
    assert report.slots[0].reason_code == "submission_missing"


def test_resource_limit_with_a_valid_passing_submission_can_pass(
    tmp_path: Path,
) -> None:
    write_run(tmp_path, "limited-seed1", termination="tool_call_limit")
    report = score_simple_milestone(tmp_path)
    assert report.numerator == 1
    assert report.denominator == 1
    assert report.slots[0].classification == "pass"


def test_provider_and_evaluator_infrastructure_are_excluded(tmp_path: Path) -> None:
    write_run(
        tmp_path,
        "provider-seed1",
        submission=False,
        diagnostic=False,
        trajectory=(
            json.dumps(
                {
                    "terminal_reason": "api_error",
                    "result": "API Error: Unable to connect (ECONNRESET)",
                }
            )
            + "\n"
        ),
    )
    write_run(
        tmp_path,
        "evaluator-seed1",
        diagnostic=False,
        diagnostic_error="TLA+ evaluator container failed to start",
    )
    report = score_simple_milestone(tmp_path)

    assert report.numerator == 0
    assert report.denominator == 0
    assert report.excluded_slot_count == 2
    assert report.excluded_slots == ["evaluator-seed1", "provider-seed1"]
    assert report.pass_rate is None
    assert report.under_40_percent is None
    assert all(slot.rerun_required for slot in report.slots)


def test_normal_completion_with_candidate_package_error_is_failure(
    tmp_path: Path,
) -> None:
    write_run(
        tmp_path,
        "bad-package-seed1",
        diagnostic=False,
        diagnostic_error="candidate must contain exactly one top-level Solution.tla",
    )
    report = score_simple_milestone(tmp_path)
    assert report.denominator == 1
    assert report.failed_slots == 1
    assert report.slots[0].classification == "fail"
    assert report.slots[0].reason_code == "submission_or_package_failed"


def test_normal_completion_without_submission_is_failure(tmp_path: Path) -> None:
    write_run(tmp_path, "missing-seed1", submission=False)
    report = score_simple_milestone(tmp_path)
    assert report.denominator == 1
    assert report.slots[0].classification == "fail"
    assert report.slots[0].reason_code == "submission_missing"


def test_batch_orchestration_error_is_an_excluded_slot(tmp_path: Path) -> None:
    batch = {
        "kind": "breadth_agent_batch_execution",
        "outcomes": [
            {
                "task_id": "x",
                "run_id": "x-seed1",
                "status": "orchestration_error",
                "run_json": str(tmp_path / "missing/run.json"),
                "error": "worker process failed",
            }
        ],
    }
    batch_path = tmp_path / "batch.json"
    batch_path.write_text(json.dumps(batch), encoding="utf-8")
    report = score_simple_milestone(tmp_path, batch_paths=[batch_path])
    assert report.excluded_slots == ["x-seed1"]
    assert report.slots[0].reason_code == "orchestration_infrastructure_error"
    assert report.denominator == 0


def test_exactly_40_percent_does_not_meet_under_40_verdict(tmp_path: Path) -> None:
    for index in range(2):
        write_run(tmp_path, f"pass{index}-seed1")
    failed = {name: True for name in SIMPLE_GATES}
    failed["sany"] = False
    for index in range(3):
        write_run(tmp_path, f"fail{index}-seed1", gates=failed)
    report = score_simple_milestone(tmp_path)
    assert report.pass_rate == 0.4
    assert report.under_40_percent is False


def test_cli_emits_diagnostic_schema_without_official_score_name(
    tmp_path: Path, capsys
) -> None:
    failed = {name: True for name in SIMPLE_GATES}
    failed["execution"] = False
    write_run(tmp_path, "failed-seed1", gates=failed)
    code = main(["score-simple-milestone", str(tmp_path)])
    payload = json.loads(capsys.readouterr().out)
    encoded = json.dumps(payload)

    assert code == 0
    assert payload["kind"] == "simple_evaluator_milestone_score"
    assert payload["numerator"] == 0
    assert payload["denominator"] == 1
    assert payload["under_40_percent"] is True
    assert "official_pass" not in encoded
    assert payload["behavioral_equivalence_assessed"] is False
