from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from .models import StrictModel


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
RESOURCE_TERMINATIONS = {
    "wall_time",
    "wall_time_limit",
    "token_limit",
    "tool_call_limit",
}


class SimpleMilestoneSlot(StrictModel):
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


class SimpleMilestoneScore(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    kind: Literal["simple_evaluator_milestone_score"] = (
        "simple_evaluator_milestone_score"
    )
    diagnostic_only: bool = True
    behavioral_equivalence_assessed: bool = False
    threshold: float = Field(default=0.4, gt=0, lt=1)
    total_slots: int = Field(ge=0)
    numerator: int = Field(ge=0)
    denominator: int = Field(ge=0)
    failed_slots: int = Field(ge=0)
    excluded_slot_count: int = Field(ge=0)
    excluded_slots: list[str]
    pass_rate: float | None
    under_40_percent: bool | None
    slots: list[SimpleMilestoneSlot]
    limitations: list[str]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON record {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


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


def _simple_gates(run: dict[str, Any]) -> dict[str, bool | None]:
    diagnostic = run.get("diagnostic")
    raw = diagnostic.get("gates") if isinstance(diagnostic, dict) else None
    return {
        name: raw.get(name) if isinstance(raw, dict) else None
        for name in SIMPLE_GATES
    }


def _apply_gate_applicability(
    diagnostic: dict[str, Any], gates: dict[str, bool | None]
) -> tuple[dict[str, bool | Literal["not_applicable"] | None], str | None]:
    """Normalize conditional gates and detect evaluator evidence errors."""

    normalized: dict[str, bool | Literal["not_applicable"] | None] = dict(gates)
    for name in CONDITIONAL_GATES:
        evidence = diagnostic.get(name)
        if not isinstance(evidence, dict):
            return normalized, f"{name}_availability_missing"
        available = evidence.get("available")
        gate = gates[name]
        if available is True:
            if (
                name == "required_action_reachability"
                and gate is None
                and evidence.get("reason") == "no_required_actions_declared"
                and evidence.get("required_actions") == []
            ):
                normalized[name] = "not_applicable"
                continue
            if (
                name == "required_action_reachability"
                and gate is None
                and (
                    (
                        evidence.get("reason") == "required_api_failed"
                        and gates["required_api"] is False
                    )
                    or (
                        evidence.get("reason") == "no_successful_tlc_run"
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
            if evidence.get("reason") != "observable_interface_missing":
                return normalized, f"{name}_unavailable_reason_inconsistent"
            if gate is not None:
                return normalized, f"{name}_gate_present_while_unavailable"
            normalized[name] = "not_applicable"
            continue
        return normalized, f"{name}_availability_missing"
    return normalized, None


def score_run(run_path: Path) -> SimpleMilestoneSlot:
    run = _read_json(run_path)
    task_id = str(run.get("task_id", "unknown-task"))
    run_id = str(run.get("run_id", run_path.parent.name))
    termination = run.get("termination_reason")
    termination = termination if isinstance(termination, str) else None
    trajectory = run.get("trajectory", "trajectory.jsonl")
    trajectory_path = Path(trajectory) if isinstance(trajectory, str) else Path()
    if not trajectory_path.is_absolute():
        trajectory_path = run_path.parent / trajectory_path
    gates = _simple_gates(run)
    submission_present = _submission_path(run_path, run).is_file()

    if _provider_api_error(trajectory_path):
        return SimpleMilestoneSlot(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="provider_api_error",
            termination_reason=termination,
            submission_present=submission_present,
            gates=gates,
            rerun_required=True,
        )

    diagnostic_error = run.get("diagnostic_error")
    if isinstance(diagnostic_error, str) and diagnostic_error:
        if not submission_present or _candidate_caused_diagnostic_error(
            diagnostic_error
        ):
            return SimpleMilestoneSlot(
                task_id=task_id,
                run_id=run_id,
                classification="fail",
                reason_code="submission_or_package_failed",
                termination_reason=termination,
                submission_present=submission_present,
                gates=gates,
            )
        return SimpleMilestoneSlot(
            task_id=task_id,
            run_id=run_id,
            classification="excluded",
            reason_code="evaluator_infrastructure_error",
            termination_reason=termination,
            submission_present=True,
            gates=gates,
            rerun_required=True,
        )

    diagnostic = run.get("diagnostic")
    if not isinstance(diagnostic, dict):
        if submission_present:
            return SimpleMilestoneSlot(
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
        return SimpleMilestoneSlot(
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
        return SimpleMilestoneSlot(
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
        return SimpleMilestoneSlot(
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
        return SimpleMilestoneSlot(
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
    return SimpleMilestoneSlot(
        task_id=task_id,
        run_id=run_id,
        classification="fail",
        reason_code=reason,
        termination_reason=termination,
        submission_present=submission_present,
        gates=applicable_gates,
    )


def _orchestration_slot(outcome: dict[str, Any]) -> SimpleMilestoneSlot:
    return SimpleMilestoneSlot(
        task_id=str(outcome.get("task_id", "unknown-task")),
        run_id=str(outcome.get("run_id", "unknown-run")),
        classification="excluded",
        reason_code="orchestration_infrastructure_error",
        rerun_required=True,
    )


def _batch_slots(batch_path: Path) -> list[SimpleMilestoneSlot]:
    batch = _read_json(batch_path)
    if batch.get("kind") != "breadth_agent_batch_execution":
        raise ValueError(f"not a breadth batch execution: {batch_path}")
    outcomes = batch.get("outcomes")
    if not isinstance(outcomes, list):
        raise ValueError(f"batch outcomes are missing: {batch_path}")
    slots: list[SimpleMilestoneSlot] = []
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


def score_simple_milestone(
    results: Path,
    *,
    batch_paths: list[Path] | None = None,
    threshold: float = 0.4,
) -> SimpleMilestoneScore:
    if not 0 < threshold < 1:
        raise ValueError("threshold must be between zero and one")
    if batch_paths:
        slots = [slot for path in batch_paths for slot in _batch_slots(path)]
    else:
        if not results.is_dir():
            raise ValueError(f"results directory does not exist: {results}")
        slots = [score_run(path) for path in sorted(results.rglob("run.json"))]
    run_ids = [slot.run_id for slot in slots]
    if len(run_ids) != len(set(run_ids)):
        raise ValueError("milestone input contains duplicate run slots")
    numerator = sum(slot.classification == "pass" for slot in slots)
    failures = sum(slot.classification == "fail" for slot in slots)
    denominator = numerator + failures
    excluded = [slot.run_id for slot in slots if slot.classification == "excluded"]
    pass_rate = numerator / denominator if denominator else None
    return SimpleMilestoneScore(
        threshold=threshold,
        total_slots=len(slots),
        numerator=numerator,
        denominator=denominator,
        failed_slots=failures,
        excluded_slot_count=len(excluded),
        excluded_slots=excluded,
        pass_rate=pass_rate,
        under_40_percent=(pass_rate < threshold if pass_rate is not None else None),
        slots=slots,
        limitations=[
            "This score measures simple evaluator completion only.",
            "It does not assess protocol behavior or equivalence.",
            "Excluded infrastructure slots require rerun and do not enter the denominator.",
        ],
    )
