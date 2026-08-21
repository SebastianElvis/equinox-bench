import json
from pathlib import Path

from tla_agent_bench.cli import main
from tla_agent_bench.report.checks import SIMPLE_CHECKS, summarize_checks


def write_run(
    root: Path,
    run_id: str,
    *,
    termination: str = "completed",
    submission: bool = True,
    checks: dict[str, bool | None] | None = None,
    diagnostic: bool = True,
    diagnostic_error: str | None = None,
    event_log: str = "{}\n",
    check_diagnostics: dict[str, object] | None = None,
) -> Path:
    run_root = root / run_id
    submission_root = run_root / "workspace/submission"
    submission_root.mkdir(parents=True)
    if submission:
        (submission_root / "Solution.tla").write_text(
            "---- MODULE Solution ----\n====\n", encoding="utf-8"
        )
    (run_root / "event_log.jsonl").write_text(event_log, encoding="utf-8")
    all_pass = {name: True for name in SIMPLE_CHECKS}
    selected_checks = checks if checks is not None else all_pass
    conditional_diagnostics = (
        check_diagnostics
        if check_diagnostics is not None
        else {
            name: {
                "available": True,
                "passed": selected_checks.get(name),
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
        "event_log": "event_log.jsonl",
        "diagnostic": (
            {
                "diagnostic_only": True,
                "diagnostic_passed": True,
                "checks": selected_checks,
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


def test_score_requires_submission_and_every_simple_check(tmp_path: Path) -> None:
    write_run(tmp_path, "pass-seed1")
    write_run(
        tmp_path,
        "resource-seed1",
        termination="token_limit",
        submission=False,
        diagnostic=False,
    )
    failed_checks = {name: True for name in SIMPLE_CHECKS}
    failed_checks["required_action_reachability"] = False
    write_run(tmp_path, "package-seed1", checks=failed_checks)
    report = summarize_checks(tmp_path)

    assert report.passed_runs == 1
    assert report.denominator == 3
    assert report.failed_runs == 2
    assert report.pass_rate == 1 / 3
    assert {run.run_id: run.reason_code for run in report.runs} == {
        "package-seed1": "one_or_more_simple_checks_failed",
        "pass-seed1": "submission_and_all_simple_checks_pass",
        "resource-seed1": "resource_limit_without_passing_submission",
    }


def test_summary_ignores_an_auxiliary_run_json(tmp_path: Path) -> None:
    record = write_run(tmp_path, "pass-seed1")
    auxiliary = record.parent / "workspace/submission/run.json"
    auxiliary.parent.mkdir(parents=True, exist_ok=True)
    auxiliary.write_text('{"candidate": true}\n', encoding="utf-8")

    report = summarize_checks(tmp_path)

    assert report.total_runs == 1


def test_missing_observable_interface_makes_conditional_checks_not_applicable(
    tmp_path: Path,
) -> None:
    checks = {name: True for name in SIMPLE_CHECKS}
    checks["required_api"] = None
    checks["required_action_reachability"] = None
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
        checks=checks,
        check_diagnostics=unavailable,
    )

    report = summarize_checks(tmp_path)

    assert report.passed_runs == 1
    assert report.denominator == 1
    assert report.runs[0].classification == "pass"
    assert report.runs[0].checks["required_api"] == "not_applicable"
    assert (
        report.runs[0].checks["required_action_reachability"]
        == "not_applicable"
    )


def test_unreported_actions_make_reachability_not_applicable(
    tmp_path: Path,
) -> None:
    """TLC named no coverage line for a declared action.

    The probe measured nothing about that action. An unmeasured action must not
    fail the submission and must not exclude the run.
    """

    checks = {name: True for name in SIMPLE_CHECKS}
    checks["required_action_reachability"] = None
    unreported = {
        "required_api": {"available": True, "passed": True, "reason": None},
        "required_action_reachability": {
            "available": True,
            "passed": None,
            "reason": "required_actions_not_reported",
            "unreported_actions": ["Philosopher"],
        },
    }
    write_run(
        tmp_path,
        "unreported-seed1",
        checks=checks,
        check_diagnostics=unreported,
    )

    report = summarize_checks(tmp_path)

    assert report.passed_runs == 1
    assert report.denominator == 1
    assert report.runs[0].classification == "pass"
    assert (
        report.runs[0].checks["required_action_reachability"]
        == "not_applicable"
    )


def test_available_conditional_check_with_null_result_is_excluded(
    tmp_path: Path,
) -> None:
    checks = {name: True for name in SIMPLE_CHECKS}
    checks["required_api"] = None
    write_run(tmp_path, "inconsistent-seed1", checks=checks)

    report = summarize_checks(tmp_path)

    assert report.denominator == 0
    assert report.excluded_runs == ["inconsistent-seed1"]
    assert report.runs[0].reason_code == "evaluator_check_applicability_error"
    assert report.runs[0].rerun_required is True


def test_no_declared_actions_makes_reachability_not_applicable(
    tmp_path: Path,
) -> None:
    checks = {name: True for name in SIMPLE_CHECKS}
    checks["required_action_reachability"] = None
    write_run(
        tmp_path,
        "no-actions-seed1",
        checks=checks,
        check_diagnostics={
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

    report = summarize_checks(tmp_path)

    assert report.passed_runs == 1
    assert report.denominator == 1
    assert report.runs[0].classification == "pass"
    assert (
        report.runs[0].checks["required_action_reachability"]
        == "not_applicable"
    )


def test_failed_execution_keeps_run_as_failure_when_reachability_cannot_run(
    tmp_path: Path,
) -> None:
    checks = {name: True for name in SIMPLE_CHECKS}
    checks["execution"] = False
    checks["required_action_reachability"] = None
    write_run(
        tmp_path,
        "execution-failed-seed1",
        checks=checks,
        check_diagnostics={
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

    report = summarize_checks(tmp_path)

    assert report.denominator == 1
    assert report.failed_runs == 1
    assert report.runs[0].classification == "fail"
    assert report.runs[0].reason_code == "one_or_more_simple_checks_failed"
    assert (
        report.runs[0].checks["required_action_reachability"]
        == "not_applicable"
    )


def test_failed_required_api_keeps_run_as_failure_when_reachability_cannot_run(
    tmp_path: Path,
) -> None:
    checks = {name: True for name in SIMPLE_CHECKS}
    checks["required_api"] = False
    checks["required_action_reachability"] = None
    write_run(
        tmp_path,
        "api-failed-seed1",
        checks=checks,
        check_diagnostics={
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

    report = summarize_checks(tmp_path)

    assert report.denominator == 1
    assert report.failed_runs == 1
    assert report.runs[0].classification == "fail"
    assert report.runs[0].reason_code == "one_or_more_simple_checks_failed"
    assert (
        report.runs[0].checks["required_action_reachability"]
        == "not_applicable"
    )


def test_missing_conditional_availability_record_is_excluded(
    tmp_path: Path,
) -> None:
    write_run(
        tmp_path,
        "missing-evidence-seed1",
        check_diagnostics={
            "required_action_reachability": {
                "available": True,
                "passed": True,
                "reason": None,
            }
        },
    )

    report = summarize_checks(tmp_path)

    assert report.denominator == 0
    assert report.excluded_runs == ["missing-evidence-seed1"]
    assert report.runs[0].reason_code == "evaluator_check_applicability_error"


def test_missing_submission_remains_failure_when_check_evidence_is_missing(
    tmp_path: Path,
) -> None:
    write_run(
        tmp_path,
        "missing-submission-seed1",
        submission=False,
        check_diagnostics={},
    )

    report = summarize_checks(tmp_path)

    assert report.denominator == 1
    assert report.failed_runs == 1
    assert report.runs[0].reason_code == "submission_missing"


def test_resource_limit_with_a_valid_passing_submission_can_pass(
    tmp_path: Path,
) -> None:
    write_run(tmp_path, "limited-seed1", termination="tool_call_limit")
    report = summarize_checks(tmp_path)
    assert report.passed_runs == 1
    assert report.denominator == 1
    assert report.runs[0].classification == "pass"


def test_provider_and_evaluator_infrastructure_are_excluded(tmp_path: Path) -> None:
    write_run(
        tmp_path,
        "provider-seed1",
        submission=False,
        diagnostic=False,
        event_log=(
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
    report = summarize_checks(tmp_path)

    assert report.passed_runs == 0
    assert report.denominator == 0
    assert report.excluded_run_count == 2
    assert report.excluded_runs == ["evaluator-seed1", "provider-seed1"]
    assert report.pass_rate is None
    assert all(run.rerun_required for run in report.runs)


def test_normal_completion_with_candidate_package_error_is_failure(
    tmp_path: Path,
) -> None:
    write_run(
        tmp_path,
        "bad-package-seed1",
        diagnostic=False,
        diagnostic_error="candidate must contain exactly one top-level Solution.tla",
    )
    report = summarize_checks(tmp_path)
    assert report.denominator == 1
    assert report.failed_runs == 1
    assert report.runs[0].classification == "fail"
    assert report.runs[0].reason_code == "submission_or_package_failed"


def test_normal_completion_without_submission_is_failure(tmp_path: Path) -> None:
    write_run(tmp_path, "missing-seed1", submission=False)
    report = summarize_checks(tmp_path)
    assert report.denominator == 1
    assert report.runs[0].classification == "fail"
    assert report.runs[0].reason_code == "submission_missing"


def test_batch_orchestration_error_is_an_excluded_run(tmp_path: Path) -> None:
    batch = {
        "kind": "task_agent_batch_execution",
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
    report = summarize_checks(tmp_path, batch_paths=[batch_path])
    assert report.excluded_runs == ["x-seed1"]
    assert report.runs[0].reason_code == "orchestration_infrastructure_error"
    assert report.denominator == 0

