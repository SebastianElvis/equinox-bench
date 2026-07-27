"""Classify one diagnostic run by its build-probe gates.

A run gets one of three verdicts. It passes when every applicable gate holds.
It fails when the candidate or its package broke a gate. It is excluded when
the harness itself failed, because an infrastructure failure is not a protocol
failure and must not enter a denominator.

This module derives no benchmark score. It reports gate completion only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from ..models import StrictModel
from .runs import RESOURCE_TERMINATIONS, attach_evaluations, read_json


ALWAYS_REQUIRED_GATES = (
    "package",
    "sany",
    "execution",
    "basic_non_vacuity",
    "action_coverage_observed",
)
CONDITIONAL_GATES = (
    "required_api",
    "required_action_reachability",
)
SIMPLE_GATES = ALWAYS_REQUIRED_GATES + CONDITIONAL_GATES


class GateSlot(StrictModel):
    """How one run answered the build-probe gates."""

    task_id: str
    run_id: str
    classification: Literal["pass", "fail", "excluded"]
    reason_code: str
    termination_reason: str | None = None
    submission_present: bool = False
    gates: dict[str, bool | Literal["not_applicable"] | None] = Field(
        default_factory=dict
    )
    rerun_required: bool = False


class GateSummary(StrictModel):
    """Gate completion across every run in one result directory.

    An excluded run leaves the denominator. `pass_rate` is therefore the
    share of runs the harness could actually judge, and `excluded_slots`
    names the ones an operator still has to rerun.
    """

    schema_version: Literal["2.0"] = "2.0"
    kind: Literal["build_gate_summary"] = "build_gate_summary"
    diagnostic_only: bool = True
    behavioral_equivalence_assessed: bool = False
    total_slots: int = Field(ge=0)
    passed_slots: int = Field(ge=0)
    failed_slots: int = Field(ge=0)
    denominator: int = Field(ge=0)
    excluded_slot_count: int = Field(ge=0)
    excluded_slots: list[str]
    pass_rate: float | None
    slots: list[GateSlot]
    limitations: list[str]


def _provider_api_error(trajectory: Path) -> bool:
    if not trajectory.is_file():
        return False
    text = trajectory.read_text(encoding="utf-8", errors="replace")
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

    The evaluation stage writes `eval/build-probe.json`. A record frozen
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


def _simple_gates(diagnostic: dict[str, Any] | None) -> dict[str, bool | None]:
    raw = diagnostic.get("gates") if isinstance(diagnostic, dict) else None
    return {
        name: raw.get(name) if isinstance(raw, dict) else None
        for name in SIMPLE_GATES
    }


def _apply_gate_applicability(
    diagnostic: dict[str, Any], gates: dict[str, bool | None]
) -> tuple[dict[str, bool | Literal["not_applicable"] | None], str | None]:
    """Normalize conditional gates and detect evaluator record errors."""

    normalized: dict[str, bool | Literal["not_applicable"] | None] = dict(gates)
    for name in CONDITIONAL_GATES:
        record = diagnostic.get(name)
        if not isinstance(record, dict):
            return normalized, f"{name}_availability_missing"
        available = record.get("available")
        gate = gates[name]
        if available is True:
            if (
                name == "required_action_reachability"
                and gate is None
                and record.get("reason") == "no_required_actions_declared"
                and record.get("required_actions") == []
            ):
                normalized[name] = "not_applicable"
                continue
            if (
                name == "required_action_reachability"
                and gate is None
                and (
                    (
                        record.get("reason") == "required_api_failed"
                        and gates["required_api"] is False
                    )
                    or (
                        record.get("reason") == "no_successful_tlc_run"
                        and gates["execution"] is False
                    )
                )
            ):
                # Reachability depends on a usable API and a successful TLC
                # run. A failed prerequisite makes the submission fail; it is
                # not evaluator infrastructure and must stay in the score.
                normalized[name] = "not_applicable"
                continue
            if gate is None:
                return normalized, f"{name}_gate_missing_while_available"
            continue
        if available is False:
            if record.get("reason") != "observable_interface_missing":
                return normalized, f"{name}_unavailable_reason_inconsistent"
            if gate is not None:
                return normalized, f"{name}_gate_present_while_unavailable"
            normalized[name] = "not_applicable"
            continue
        return normalized, f"{name}_availability_missing"
    return normalized, None


def score_run(run_path: Path) -> GateSlot:
    run = attach_evaluations(run_path.parent, read_json(run_path))
    task_id = str(run.get("task_id", "unknown-task"))
    run_id = str(run.get("run_id", run_path.parent.name))
    termination = run.get("termination_reason")
    termination = termination if isinstance(termination, str) else None
    trajectory = run.get("trajectory", "trajectory.jsonl")
    trajectory_path = Path(trajectory) if isinstance(trajectory, str) else Path()
    if not trajectory_path.is_absolute():
        trajectory_path = run_path.parent / trajectory_path
    diagnostic, diagnostic_error = _build_probe(run)
    gates = _simple_gates(diagnostic)
    submission_present = _submission_path(run_path, run).is_file()

    if _provider_api_error(trajectory_path):
        return GateSlot(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="provider_api_error",
            termination_reason=termination,
            submission_present=submission_present,
            gates=gates,
            rerun_required=True,
        )

    if diagnostic_error:
        if not submission_present or _candidate_caused_diagnostic_error(
            diagnostic_error
        ):
            return GateSlot(
                task_id=task_id,
                run_id=run_id,
                classification="fail",
                reason_code="submission_or_package_failed",
                termination_reason=termination,
                submission_present=submission_present,
                gates=gates,
            )
        return GateSlot(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="evaluator_infrastructure_error",
            termination_reason=termination,
            submission_present=True,
            gates=gates,
            rerun_required=True,
        )

    if not isinstance(diagnostic, dict):
        if submission_present:
            return GateSlot(
                task_id=task_id,
                run_id=run_id,
                classification="excluded",
                reason_code="evaluator_result_missing",
                termination_reason=termination,
                submission_present=True,
                gates=gates,
                rerun_required=True,
            )
        reason = (
            "resource_limit_without_passing_submission"
            if termination in RESOURCE_TERMINATIONS
            else "submission_missing"
        )
        return GateSlot(
            task_id=task_id,
            run_id=run_id,
            classification="fail",
            reason_code=reason,
            termination_reason=termination,
            submission_present=False,
            gates=gates,
        )

    if not submission_present:
        reason = (
            "resource_limit_without_passing_submission"
            if termination in RESOURCE_TERMINATIONS
            else "submission_missing"
        )
        return GateSlot(
            task_id=task_id,
            run_id=run_id,
            classification="fail",
            reason_code=reason,
            termination_reason=termination,
            submission_present=False,
            gates=gates,
        )

    applicable_gates, applicability_error = _apply_gate_applicability(
        diagnostic, gates
    )
    if applicability_error is not None:
        return GateSlot(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="evaluator_gate_applicability_error",
            termination_reason=termination,
            submission_present=submission_present,
            gates=applicable_gates,
            rerun_required=True,
        )

    all_gates_pass = all(
        applicable_gates[name] is True for name in ALWAYS_REQUIRED_GATES
    ) and all(
        applicable_gates[name] in (True, "not_applicable")
        for name in CONDITIONAL_GATES
    )
    if submission_present and all_gates_pass:
        return GateSlot(
            task_id=task_id,
            run_id=run_id,
            classification="pass",
            reason_code="submission_and_all_simple_gates_pass",
            termination_reason=termination,
            submission_present=True,
            gates=applicable_gates,
        )
    reason = (
        "resource_limit_without_passing_submission"
        if termination in RESOURCE_TERMINATIONS
        else (
            "submission_missing"
            if not submission_present
            else "one_or_more_simple_gates_failed"
        )
    )
    return GateSlot(
        task_id=task_id,
        run_id=run_id,
        classification="fail",
        reason_code=reason,
        termination_reason=termination,
        submission_present=submission_present,
        gates=applicable_gates,
    )


def _orchestration_slot(outcome: dict[str, Any]) -> GateSlot:
    return GateSlot(
        task_id=str(outcome.get("task_id", "unknown-task")),
        run_id=str(outcome.get("run_id", "unknown-run")),
        classification="excluded",
        reason_code="orchestration_infrastructure_error",
        rerun_required=True,
    )


def _batch_slots(batch_path: Path) -> list[GateSlot]:
    batch = read_json(batch_path)
    if batch.get("kind") != "task_agent_batch_execution":
        raise ValueError(f"not a task batch execution: {batch_path}")
    outcomes = batch.get("outcomes")
    if not isinstance(outcomes, list):
        raise ValueError(f"batch outcomes are missing: {batch_path}")
    slots: list[GateSlot] = []
    for outcome in outcomes:
        if not isinstance(outcome, dict):
            raise ValueError(f"invalid batch outcome: {batch_path}")
        if outcome.get("status") == "orchestration_error":
            slots.append(_orchestration_slot(outcome))
            continue
        raw_path = outcome.get("run_json")
        if not isinstance(raw_path, str) or not raw_path:
            slots.append(_orchestration_slot(outcome))
            continue
        run_path = Path(raw_path)
        if not run_path.is_absolute():
            run_path = batch_path.parent / run_path
        if not run_path.is_file():
            slots.append(_orchestration_slot(outcome))
            continue
        slots.append(score_run(run_path))
    return slots


def _classify(run_path: Path) -> GateSlot:
    """Classify one run, and report an unreadable record as excluded.

    A result directory can hold a record that a batch is still writing, or
    one that a crash truncated. That is a harness failure, so it leaves the
    denominator instead of stopping the whole summary.
    """

    try:
        return score_run(run_path)
    except (OSError, ValueError) as exc:
        return GateSlot(
            task_id="unknown-task",
            run_id=run_path.parent.name,
            classification="excluded",
            reason_code="unreadable_run_record",
            rerun_required=True,
            gates={name: None for name in SIMPLE_GATES},
        )


def summarize_gates(
    results: Path,
    *,
    batch_paths: list[Path] | None = None,
) -> GateSummary:
    """Classify every run below `results` and count the verdicts."""

    if batch_paths:
        slots = [slot for path in batch_paths for slot in _batch_slots(path)]
    else:
        if not results.is_dir():
            raise ValueError(f"results directory does not exist: {results}")
        slots = [
            _classify(path) for path in sorted(results.rglob("run.json"))
        ]
    run_ids = [slot.run_id for slot in slots]
    if len(run_ids) != len(set(run_ids)):
        raise ValueError("gate input contains duplicate run slots")
    passed = sum(slot.classification == "pass" for slot in slots)
    failures = sum(slot.classification == "fail" for slot in slots)
    denominator = passed + failures
    excluded = [slot.run_id for slot in slots if slot.classification == "excluded"]
    return GateSummary(
        total_slots=len(slots),
        passed_slots=passed,
        failed_slots=failures,
        denominator=denominator,
        excluded_slot_count=len(excluded),
        excluded_slots=excluded,
        pass_rate=passed / denominator if denominator else None,
        slots=slots,
        limitations=[
            "This summary measures build-probe gate completion only.",
            "It does not assess protocol behavior or equivalence.",
            "An excluded run needs a rerun and leaves the denominator.",
        ],
    )
