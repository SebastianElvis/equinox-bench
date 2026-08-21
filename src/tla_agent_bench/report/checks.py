"""Classify one diagnostic run by its build-probe checks.

A run gets one of three verdicts. It passes when every applicable check holds.
It fails when the candidate or its package fails a check. It is excluded when
the evaluation system fails. An infrastructure failure is not a protocol
failure and must not enter a denominator.

This module derives no benchmark score. It reports check completion only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from ..models import StrictModel
from .runs import RESOURCE_TERMINATIONS, attach_evaluations, read_json


ALWAYS_REQUIRED_CHECKS = (
    "package",
    "sany",
    "execution",
    "state_reached",
    "action_coverage_observed",
)
CONDITIONAL_CHECKS = (
    "required_api",
    "required_action_reachability",
)
SIMPLE_CHECKS = ALWAYS_REQUIRED_CHECKS + CONDITIONAL_CHECKS


class CheckRun(StrictModel):
    """How one run answered the build-probe checks."""

    task_id: str
    run_id: str
    classification: Literal["pass", "fail", "excluded"]
    reason_code: str
    termination_reason: str | None = None
    submission_present: bool = False
    checks: dict[str, bool | Literal["not_applicable"] | None] = Field(
        default_factory=dict
    )
    rerun_required: bool = False


class CheckSummary(StrictModel):
    """Check completion across every run in one result directory.

    The report excludes an infrastructure failure from the denominator.
    `pass_rate` is the share of runs that the evaluation system evaluated.
    """

    schema_version: Literal["3.0"] = "3.0"
    kind: Literal["build_check_summary"] = "build_check_summary"
    diagnostic_only: bool = True
    behavior_compared: bool = False
    total_runs: int = Field(ge=0)
    passed_runs: int = Field(ge=0)
    failed_runs: int = Field(ge=0)
    denominator: int = Field(ge=0)
    excluded_run_count: int = Field(ge=0)
    excluded_runs: list[str]
    pass_rate: float | None
    runs: list[CheckRun]
    limitations: list[str]


def _provider_api_error(event_log: Path) -> bool:
    if not event_log.is_file():
        return False
    text = event_log.read_text(encoding="utf-8", errors="replace")
    if "API Error:" in text or "ECONNRESET" in text:
        return True
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get("terminal_reason") == "api_error":
            return True
    return False


def _candidate_caused_diagnostic_error(message: str) -> bool:
    normalized = message.lower()
    return any(
        marker in normalized
        for marker in (
            "candidate must",
            "candidate directory",
            "candidate package",
            "candidate config",
            "candidate exceeds",
            "solution.tla",
            "may not contain symlinks",
        )
    )


def _submission_path(run_path: Path, run: dict[str, Any]) -> Path:
    workspace = run.get("workspace", "workspace")
    if not isinstance(workspace, str) or not workspace:
        return run_path.parent / "workspace/submission/Solution.tla"
    root = Path(workspace)
    if not root.is_absolute():
        root = run_path.parent / root
    return root / "submission/Solution.tla"


def _build_probe(run: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """Return the build-probe verdict and error for one joined run record.

    The evaluation stage writes `eval/build-probe.json`. A record saved
    before that stage existed carries the verdict inline instead, so this
    reader accepts both and prefers the evaluator record.
    """

    record = run.get("evaluations", {}).get("build-probe")
    if isinstance(record, dict):
        if record.get("stale"):
            return None, (
                "build-probe record scored a different candidate; "
                "re-evaluate with --refresh"
            )
        if record.get("status") == "completed":
            return record.get("verdict"), None
        return None, record.get("error")
    diagnostic = run.get("diagnostic")
    error = run.get("diagnostic_error")
    return (
        diagnostic if isinstance(diagnostic, dict) else None,
        error if isinstance(error, str) and error else None,
    )


def _simple_checks(diagnostic: dict[str, Any] | None) -> dict[str, bool | None]:
    raw = diagnostic.get("checks") if isinstance(diagnostic, dict) else None
    checks = {
        name: raw.get(name) if isinstance(raw, dict) else None
        for name in SIMPLE_CHECKS
    }
    return checks


def _apply_check_applicability(
    diagnostic: dict[str, Any], checks: dict[str, bool | None]
) -> tuple[dict[str, bool | Literal["not_applicable"] | None], str | None]:
    """Normalize conditional checks and detect evaluator record errors."""

    normalized: dict[str, bool | Literal["not_applicable"] | None] = dict(checks)
    for name in CONDITIONAL_CHECKS:
        record = diagnostic.get(name)
        if not isinstance(record, dict):
            return normalized, f"{name}_availability_missing"
        available = record.get("available")
        check = checks[name]
        if available is True:
            if (
                name == "required_action_reachability"
                and check is None
                and record.get("reason") == "no_required_actions_declared"
                and record.get("required_actions") == []
            ):
                normalized[name] = "not_applicable"
                continue
            if (
                name == "required_action_reachability"
                and check is None
                and (
                    (
                        record.get("reason") == "required_api_failed"
                        and checks["required_api"] is False
                    )
                    or (
                        record.get("reason") == "no_successful_tlc_run"
                        and checks["execution"] is False
                    )
                )
            ):
                # Reachability depends on a usable API and a successful TLC
                # run. A failed prerequisite makes the submission fail; it is
                # not evaluator infrastructure and must stay in the score.
                normalized[name] = "not_applicable"
                continue
            if (
                name == "required_action_reachability"
                and check is None
                and record.get("reason") in {
                    "required_actions_not_reported",
                    "no_exhaustive_tlc_run",
                }
            ):
                # TLC named no coverage line for these actions, so the probe
                # measured nothing about them. An unmeasured action is not a
                # failed action. The behavior checks still compare the
                # submission, so this leaves no way past a scored check.
                normalized[name] = "not_applicable"
                continue
            if check is None:
                return normalized, f"{name}_check_missing_while_available"
            continue
        if available is False:
            if record.get("reason") != "observable_interface_missing":
                return normalized, f"{name}_unavailable_reason_inconsistent"
            if check is not None:
                return normalized, f"{name}_check_present_while_unavailable"
            normalized[name] = "not_applicable"
            continue
        return normalized, f"{name}_availability_missing"
    return normalized, None


def score_run(run_path: Path) -> CheckRun:
    run = attach_evaluations(run_path.parent, read_json(run_path))
    task_id = str(run.get("task_id", "unknown-task"))
    run_id = str(run.get("run_id", run_path.parent.name))
    termination = run.get("termination_reason")
    termination = termination if isinstance(termination, str) else None
    event_log = run.get("event_log") or "event-log.jsonl"
    event_log_path = Path(event_log) if isinstance(event_log, str) else Path()
    if not event_log_path.is_absolute():
        event_log_path = run_path.parent / event_log_path
    diagnostic, diagnostic_error = _build_probe(run)
    checks = _simple_checks(diagnostic)
    submission_present = _submission_path(run_path, run).is_file()

    if _provider_api_error(event_log_path):
        return CheckRun(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="provider_api_error",
            termination_reason=termination,
            submission_present=submission_present,
            checks=checks,
            rerun_required=True,
        )

    if diagnostic_error:
        if not submission_present or _candidate_caused_diagnostic_error(
            diagnostic_error
        ):
            return CheckRun(
                task_id=task_id,
                run_id=run_id,
                classification="fail",
                reason_code="submission_or_package_failed",
                termination_reason=termination,
                submission_present=submission_present,
                checks=checks,
            )
        return CheckRun(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="evaluator_infrastructure_error",
            termination_reason=termination,
            submission_present=True,
            checks=checks,
            rerun_required=True,
        )

    if not isinstance(diagnostic, dict):
        if submission_present:
            return CheckRun(
                task_id=task_id,
                run_id=run_id,
                classification="excluded",
                reason_code="evaluator_result_missing",
                termination_reason=termination,
                submission_present=True,
                checks=checks,
                rerun_required=True,
            )
        reason = (
            "resource_limit_without_passing_submission"
            if termination in RESOURCE_TERMINATIONS
            else "submission_missing"
        )
        return CheckRun(
            task_id=task_id,
            run_id=run_id,
            classification="fail",
            reason_code=reason,
            termination_reason=termination,
            submission_present=False,
            checks=checks,
        )

    if not submission_present:
        reason = (
            "resource_limit_without_passing_submission"
            if termination in RESOURCE_TERMINATIONS
            else "submission_missing"
        )
        return CheckRun(
            task_id=task_id,
            run_id=run_id,
            classification="fail",
            reason_code=reason,
            termination_reason=termination,
            submission_present=False,
            checks=checks,
        )

    applicable_checks, applicability_error = _apply_check_applicability(
        diagnostic, checks
    )
    if applicability_error is not None:
        return CheckRun(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="evaluator_check_applicability_error",
            termination_reason=termination,
            submission_present=submission_present,
            checks=applicable_checks,
            rerun_required=True,
        )

    all_checks_pass = all(
        applicable_checks[name] is True for name in ALWAYS_REQUIRED_CHECKS
    ) and all(
        applicable_checks[name] in (True, "not_applicable")
        for name in CONDITIONAL_CHECKS
    )
    if submission_present and all_checks_pass:
        return CheckRun(
            task_id=task_id,
            run_id=run_id,
            classification="pass",
            reason_code="submission_and_all_simple_checks_pass",
            termination_reason=termination,
            submission_present=True,
            checks=applicable_checks,
        )
    reason = (
        "resource_limit_without_passing_submission"
        if termination in RESOURCE_TERMINATIONS
        else (
            "submission_missing"
            if not submission_present
            else "one_or_more_simple_checks_failed"
        )
    )
    return CheckRun(
        task_id=task_id,
        run_id=run_id,
        classification="fail",
        reason_code=reason,
        termination_reason=termination,
        submission_present=submission_present,
        checks=applicable_checks,
    )


def _orchestration_run(outcome: dict[str, Any]) -> CheckRun:
    return CheckRun(
        task_id=str(outcome.get("task_id", "unknown-task")),
        run_id=str(outcome.get("run_id", "unknown-run")),
        classification="excluded",
        reason_code="orchestration_infrastructure_error",
        rerun_required=True,
    )


def _batch_runs(batch_path: Path) -> list[CheckRun]:
    batch = read_json(batch_path)
    if batch.get("kind") != "task_agent_batch_execution":
        raise ValueError(f"not a task batch execution: {batch_path}")
    outcomes = batch.get("outcomes")
    if not isinstance(outcomes, list):
        raise ValueError(f"batch outcomes are missing: {batch_path}")
    runs: list[CheckRun] = []
    for outcome in outcomes:
        if not isinstance(outcome, dict):
            raise ValueError(f"invalid batch outcome: {batch_path}")
        if outcome.get("status") == "orchestration_error":
            runs.append(_orchestration_run(outcome))
            continue
        raw_path = outcome.get("run_json")
        if not isinstance(raw_path, str) or not raw_path:
            runs.append(_orchestration_run(outcome))
            continue
        run_path = Path(raw_path)
        if not run_path.is_absolute():
            run_path = batch_path.parent / run_path
        if not run_path.is_file():
            runs.append(_orchestration_run(outcome))
            continue
        runs.append(score_run(run_path))
    return runs


def _classify(run_path: Path) -> CheckRun:
    """Classify one run, and report an unreadable record as excluded.

    A result directory can hold a record that a batch is still writing, or
    one that a crash truncated. That is a evaluation system failure, so it leaves the
    denominator instead of stopping the whole summary.
    """

    try:
        return score_run(run_path)
    except (OSError, ValueError) as exc:
        return CheckRun(
            task_id="unknown-task",
            run_id=run_path.parent.name,
            classification="excluded",
            reason_code="unreadable_run_record",
            rerun_required=True,
            checks={name: None for name in SIMPLE_CHECKS},
        )


def summarize_checks(
    results: Path,
    *,
    batch_paths: list[Path] | None = None,
) -> CheckSummary:
    """Classify every run below `results` and count the verdicts."""

    if batch_paths:
        runs = [run for path in batch_paths for run in _batch_runs(path)]
    else:
        if not results.is_dir():
            raise ValueError(f"results directory does not exist: {results}")
        runs = [
            _classify(path) for path in sorted(results.glob("*/run.json"))
        ]
    run_ids = [run.run_id for run in runs]
    if len(run_ids) != len(set(run_ids)):
        raise ValueError("check input contains duplicate run IDs")
    passed = sum(run.classification == "pass" for run in runs)
    failures = sum(run.classification == "fail" for run in runs)
    denominator = passed + failures
    excluded = [run.run_id for run in runs if run.classification == "excluded"]
    return CheckSummary(
        total_runs=len(runs),
        passed_runs=passed,
        failed_runs=failures,
        denominator=denominator,
        excluded_run_count=len(excluded),
        excluded_runs=excluded,
        pass_rate=passed / denominator if denominator else None,
        runs=runs,
        limitations=[
            "This summary measures build-probe check completion only.",
            "It does not assess protocol behavior or equivalence.",
            "An excluded run needs a rerun and leaves the denominator.",
        ],
    )
