"""Score source-derived negative controls through the complete evaluator."""

from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter
from enum import StrEnum
from pathlib import Path
from typing import Any

from tla_agent_bench.evaluator import (
    Check,
    SandboxFailure,
    resolve_control_image,
    score_in_docker,
)
from tla_agent_bench.io import directory_digest
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    evaluator_code_sha256,
)
from tla_agent_bench.tla.behavior import (
    load_behavior_contract,
    source_closure_paths,
)
from tla_agent_bench.tla.controls import (
    BehaviorControl,
    control_next_definition,
    initial_state,
)
from tla_agent_bench.tla.probe import pinned_toolchain
from tla_toolkit.semantics import SemanticsUnavailable

from .behavior_suitability import (
    selected_small_configuration,
    stage_control_task,
    write_control_submission,
)

ROOT = Path(__file__).resolve().parents[2]

#: The behavior check that each control must fail.
TARGET_CHECKS = {
    BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR: Check.REQUIRED_BEHAVIOR,
    BehaviorControl.ADD_FOREIGN_STEP: Check.EXTRA_BEHAVIOR,
}

#: The TLC findings that show a behavior difference. TLC reports a violated
#: step property as a temporal property.
DIFFERENCE_VIOLATIONS = ("safety", "liveness")


class Evidence(StrEnum):
    """What one behavior check established."""

    AGREEMENT = "agreement"
    #: TLC completed the comparison and found a step that differs.
    DIFFERENCE = "behavior_difference"
    #: TLC stopped for another reason, for example while it evaluated an
    #: expression. The check fails, but no comparison found a difference.
    EVALUATION_ERROR = "evaluation_error"
    RESOURCE_LIMIT = "resource_limit"
    INFRASTRUCTURE_ERROR = "infrastructure_error"
    NOT_RUN = "not_run"


class Outcome(StrEnum):
    """The result of one negative control."""

    #: The target check found a behavior difference, and the other behavior
    #: check found none.
    REJECTED = "rejected"
    #: The target check completed and found no difference. The evaluator
    #: missed the difference that the control adds.
    MISSED = "missed"
    #: A check failed, but not for the difference that the control adds.
    WRONG_REASON = "rejected_for_another_reason"
    #: A check reached its resource limit, or the scoring did not complete.
    NO_VERDICT = "no_verdict"
    #: The positive control of the task did not pass, so a rejection proves
    #: nothing about the added difference.
    NO_BASELINE = "no_baseline"
    #: The curator could not build the control.
    NOT_BUILDABLE = "not_buildable"


#: The outcomes in which the comparison decided the control.
DECIDED = (Outcome.REJECTED, Outcome.MISSED)


def check_evidence(check: dict[str, Any] | None) -> Evidence:
    """Read what one behavior check established from its private diagnostics."""

    if check is None or not check.get("checks_run"):
        return Evidence.NOT_RUN
    verdict = check.get("verdict")
    if verdict == "pass":
        return Evidence.AGREEMENT
    if verdict == "resource_limit":
        return Evidence.RESOURCE_LIMIT
    if verdict != "fail":
        return Evidence.INFRASTRUCTURE_ERROR
    diagnostics = check.get("diagnostics") or {}
    inclusion = diagnostics.get("trace_inclusion")
    if isinstance(inclusion, dict) and inclusion.get("included") is False:
        return Evidence.DIFFERENCE
    tlc = diagnostics.get("tlc") or {}
    if tlc.get("violation") in DIFFERENCE_VIOLATIONS:
        return Evidence.DIFFERENCE
    return Evidence.EVALUATION_ERROR


def control_outcome(
    target: Check, evidence: dict[Check, Evidence], *, baseline_passed: bool
) -> Outcome:
    """Classify one negative control from the two behavior checks.

    The target check decides the control. When it finds a difference, the other
    check must not fail, but it can reach its resource limit.
    """

    if not baseline_passed:
        return Outcome.NO_BASELINE
    (other,) = set(evidence) - {target}
    if evidence[target] is Evidence.AGREEMENT:
        return Outcome.MISSED
    if evidence[target] is Evidence.DIFFERENCE:
        if evidence[other] in (Evidence.AGREEMENT, Evidence.RESOURCE_LIMIT):
            return Outcome.REJECTED
        if evidence[other] in (Evidence.DIFFERENCE, Evidence.EVALUATION_ERROR):
            return Outcome.WRONG_REASON
        return Outcome.NO_VERDICT
    if evidence[target] is Evidence.EVALUATION_ERROR:
        return Outcome.WRONG_REASON
    return Outcome.NO_VERDICT


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Count every outcome, and keep coverage apart from the rejection rate."""

    summary: dict[str, Any] = {}
    for control in BehaviorControl:
        outcomes = Counter(
            record["outcome"] for record in records if record["control"] == control
        )
        planned = sum(outcomes.values())
        decided = sum(outcomes[item] for item in DECIDED)
        summary[control.value] = {
            "planned": planned,
            "decided": decided,
            "verdict_coverage": decided / planned if planned else None,
            "rejection_rate": (
                outcomes[Outcome.REJECTED] / decided if decided else None
            ),
            "outcomes": {item.value: outcomes[item] for item in Outcome},
        }
    return summary


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task", type=Path, nargs="+")
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds,
    )
    parser.add_argument(
        "--workers", type=int, default=SCORED_EVALUATOR_PROFILE.workers
    )
    parser.add_argument("--evaluator-image", default="tla-agent-bench:local")
    parser.add_argument("--output", type=Path)


def run(args: argparse.Namespace) -> int:
    image, image_code = resolve_control_image(args.evaluator_image)
    if image_code != evaluator_code_sha256(ROOT):
        raise ValueError("the evaluator image code digest differs from the checkout")
    # The host toolchain prints one initial state of the trusted source copy.
    # The container scores every control.
    toolchain = pinned_toolchain(max_heap_gb=SCORED_EVALUATOR_PROFILE.java_heap_gb)

    baselines: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    for task_root in sorted(
        (path.resolve() for path in args.task), key=lambda path: path.name
    ):
        digest = directory_digest(task_root)
        with tempfile.TemporaryDirectory(
            prefix=f"tlabench-control-{task_root.name}-"
        ) as raw:
            package = Path(raw) / "task"
            task = stage_control_task(task_root, package)

            def score(name: str, build: Any) -> dict[str, Any]:
                submission = Path(raw) / name
                submission.mkdir()
                return _score(
                    lambda: write_control_submission(
                        submission, package, task, next_definition=build()
                    ),
                    lambda: score_in_docker(
                        package,
                        submission,
                        image=image,
                        workers=args.workers,
                        behavior_timeout_seconds=args.timeout_seconds,
                    ),
                )

            baseline = score("baseline", lambda: None)
            baselines.append(
                {"task": task_root.name, "task_digest": digest, **baseline}
            )
            print(
                f"{task_root.name} baseline: "
                + (baseline["error"] or str(baseline["gates"])),
                flush=True,
            )
            state: dict[str, str] | None = None
            for control in BehaviorControl:

                def build() -> str:
                    nonlocal state
                    if state is None:
                        state = _initial_state(package, task, toolchain)
                    return control_next_definition(
                        control, load_behavior_contract(package), state
                    )

                result = score(control.value, build)
                target = TARGET_CHECKS[control]
                if result["stage"] is not None:
                    outcome = (
                        Outcome.NOT_BUILDABLE
                        if result["stage"] == "build"
                        else Outcome.NO_VERDICT
                    )
                else:
                    outcome = control_outcome(
                        target,
                        {
                            check: Evidence(result["evidence"][check.value])
                            for check in TARGET_CHECKS.values()
                        },
                        baseline_passed=baseline["passed"],
                    )
                records.append(
                    {
                        "task": task_root.name,
                        "task_digest": digest,
                        "control": control.value,
                        "target_check": target.value,
                        "outcome": outcome.value,
                        "detected": outcome is Outcome.REJECTED,
                        **result,
                    }
                )
                print(f"{task_root.name} {control.value}: {outcome.value}", flush=True)

    payload = {
        "schema_version": "2.0",
        "kind": "source_derived_behavior_control_calibration",
        "timeout_seconds_per_direction": args.timeout_seconds,
        "workers": args.workers,
        "evaluator_image": image,
        "summary": summarize(records),
        "baselines": baselines,
        "records": records,
    }
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output is None:
        print(text, end="")
    else:
        args.output.write_text(text, encoding="utf-8")
    return 0 if all(record["detected"] for record in records) else 2


def _public_config(package: Path, task: TaskSpec) -> str:
    small = selected_small_configuration(task)
    return (package / small.config).read_text(encoding="utf-8")


def _initial_state(package: Path, task: TaskSpec, toolchain: Any) -> dict[str, str]:
    return initial_state(
        package / "upstream" / task.source_record.root,
        load_behavior_contract(package),
        _public_config(package, task),
        toolchain,
        modules=source_closure_paths(task, package),
    )


def _score_record(result: dict[str, Any]) -> dict[str, Any]:
    """Keep the public part of one score. It holds no trace and no module name."""

    checks = {item["check"]: item for item in result["checks"]}
    return {
        "passed": bool(result["passed"]),
        "submission_digest": result["submission_digest"],
        "gates": {check.value: checks[check.value]["verdict"] for check in Check},
        "evidence": {
            check.value: check_evidence(checks.get(check.value)).value
            for check in TARGET_CHECKS.values()
        },
        "stage": None,
        "error": None,
    }


def _score(build: Any, score: Any) -> dict[str, Any]:
    """Build one control and score it. Keep the stage and reason of an error.

    An error of the copy is a property of the control. An error of the
    container is an infrastructure error, so the control gets no verdict. The
    container also reports a submission that validation rejects. A missing
    toolchain stops the calibration.
    """

    stage = "build"
    try:
        build()
        stage = "score"
        return _score_record(score())
    except SemanticsUnavailable:
        raise
    except (OSError, RuntimeError, ValueError, SandboxFailure) as exc:
        return _failure(stage, exc)


def _failure(stage: str, exc: Exception) -> dict[str, Any]:
    return {
        "passed": False,
        "submission_digest": None,
        "gates": {},
        "evidence": {},
        "stage": stage,
        "error": f"{type(exc).__name__}: {exc}",
    }
