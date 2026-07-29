"""Score one frozen candidate against the pinned upstream module.

The scoring reference is the upstream TLA+ module that the task package
imported byte for byte. No golden spec exists.

The oracle applies five mandatory gates, in strictness order:

1. ``package_build``       the package is safe and SANY accepts ``Solution``.
2. ``execution``           TLC runs the candidate under its declared finite
                           configuration, inside the budget, and terminates
                           normally.
3. ``non_vacuity``         the candidate reaches more than one distinct state.
4. ``under_specification`` the candidate admits every upstream behavior.
5. ``over_specification``  the candidate admits no behavior the upstream
                           forbids.

Gates 4 and 5 read the two direction gates of
``tla.semantics.evaluate_task_semantics``. That function compares the pinned
upstream module with the candidate module ``Solution`` under the semantic
contract and the finite configuration that the task package holds.

A gate the evaluator could not complete gets the verdict
``infrastructure_error``, and the result names it. An infrastructure failure is
not a protocol failure, so such a result never counts against the candidate.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any

from .. import __version__
from ..interface import declared_interface, signature
from ..io import directory_digest
from ..models import DeclaredInterface, ModelConfiguration, ProcessResult, TaskSpec
from ..tla.probe import DEFAULT_TIMEOUT_SECONDS
from ..tla.semantics import evaluate_task_semantics
from ..tla.surface import parse_signature_parameters
from ..tla.toolchain import TlaToolchain, sany_succeeded
from .schema import Gate, GateResult, GateVerdict, TaskResult
from .validation import ValidationFailure, validate_submission, validate_task_package

#: The task package files that hold the scoring reference.
SEMANTIC_CONTRACT = "analysis/semantic-validation/contract.yaml"
SEMANTIC_CONFIG = "analysis/semantic-validation/config.cfg"

#: The evaluator writes this module beside the candidate. It forces SANY to
#: resolve every required public name at its exact arity.
INTERFACE_MODULE = "CandidateInterface.tla"

#: Which direction of the upstream comparison answers which oracle gate.
SEMANTIC_DIRECTIONS: dict[Gate, str] = {
    Gate.UNDER_SPECIFICATION: "upstream_behavior_in_wrapper",
    Gate.OVER_SPECIFICATION: "wrapper_behavior_in_upstream",
}

#: The semantic verdicts that report a protocol difference. Every other
#: verdict says the evaluator could not complete the comparison.
_SEMANTIC_VERDICTS: dict[str | None, GateVerdict] = {
    "pass": "pass",
    "semantic_mismatch": "fail",
}

_SEMANTIC_SUMMARIES: dict[GateVerdict, str] = {
    "pass": "The upstream comparison agreed in this direction.",
    "fail": "The upstream comparison found a behavior difference.",
    "infrastructure_error": "The evaluator could not complete this comparison.",
}


def _candidate_interface_module(interface: DeclaredInterface) -> str:
    """Force SANY to resolve every required public name at its exact arity.

    An action and an operator carry a declared signature, so this module
    repeats that signature. It adds no type and no description, because the
    task package declares neither for these names.
    """

    lines = [
        "--------------- MODULE CandidateInterface ---------------",
        "EXTENDS Solution",
        "",
    ]
    for label, values in (
        ("Action", interface.actions),
        ("Operator", interface.operators),
    ):
        for value in values:
            rendered = signature(*parse_signature_parameters(value))
            lines.append(f"TlaAgentBenchReserved{label}_{rendered} == {rendered}")
    if interface.variables:
        lines.append(
            "TlaAgentBenchReservedObservableVariables == <<"
            + ", ".join(interface.variables)
            + ">>"
        )
    lines.extend(["", "=" * 64, ""])
    return "\n".join(lines)


def _copy_tree_without_overwrite(
    source: Path,
    destination: Path,
    *,
    allow_identical: bool = False,
) -> None:
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        target = destination / path.relative_to(source)
        if target.exists():
            if allow_identical and target.read_bytes() == path.read_bytes():
                continue
            raise ValidationFailure(
                f"evaluator file collides with submission: {target.name}"
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def semantic_reference(task_root: Path) -> tuple[Path, Path]:
    """Locate the semantic contract and the finite config, or fail closed.

    A task package without both files has no scoring reference. That is an
    error in the package, not a permissive default.
    """

    # `evaluate_task_semantics` reads a path that is absolute or relative to
    # the package root, so resolve both here.
    contract = (task_root / SEMANTIC_CONTRACT).resolve()
    config = (task_root / SEMANTIC_CONFIG).resolve()
    missing = [
        name
        for name, path in ((SEMANTIC_CONTRACT, contract), (SEMANTIC_CONFIG, config))
        if not path.is_file()
    ]
    if missing:
        raise ValidationFailure(
            "the task package omits the scoring reference: " + ", ".join(missing)
        )
    return contract, config


def execution_configuration(task: TaskSpec) -> ModelConfiguration:
    """Return the small configuration that bounds the execution gate."""

    for configuration in task.configurations:
        if configuration.kind == "small":
            return configuration
    raise ValidationFailure("the task declares no small configuration")


def _tlc_summary(result: ProcessResult) -> dict[str, Any]:
    return {
        "exit_code": result.exit_code,
        "timed_out": result.timed_out,
        "duration_seconds": round(result.duration_seconds, 3),
        "states_found": result.states_found,
        "distinct_states": result.distinct_states,
    }


def _semantic_gate(
    gate: Gate, direction: str, semantic: dict[str, Any] | None
) -> GateResult:
    """Turn one direction of the upstream comparison into one gate result.

    A candidate that SANY rejects reaches no comparison. That failure belongs
    to the candidate. An absent or unknown direction record instead means the
    evaluator could not complete the comparison, which is an infrastructure
    error and never a protocol failure.
    """

    if semantic is None:
        return GateResult(
            gate=gate,
            passed=False,
            verdict="fail",
            checks_run=0,
            summary="The package did not build, so no comparison ran.",
        )
    gates = semantic.get("gates")
    record = gates.get(direction) if isinstance(gates, dict) else None
    raw = record.get("verdict") if isinstance(record, dict) else None
    verdict = _SEMANTIC_VERDICTS.get(raw, "infrastructure_error")
    return GateResult(
        gate=gate,
        passed=verdict == "pass",
        verdict=verdict,
        checks_run=1,
        summary=_SEMANTIC_SUMMARIES[verdict],
        diagnostics=record if isinstance(record, dict) else {},
    )


def score_task(
    task_root: Path,
    submission_root: Path,
    toolchain: TlaToolchain,
    *,
    workers: int = 1,
    semantic_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> TaskResult:
    """Apply the five mandatory gates to one frozen candidate."""

    task = validate_task_package(task_root)
    manifest = validate_submission(task_root, submission_root)
    interface = declared_interface(task_root)
    if interface is None:
        raise ValidationFailure("the task package declares no observable interface")
    contract_path, config_path = semantic_reference(task_root)
    bound = execution_configuration(task)

    gates: list[GateResult] = []
    runs: dict[str, dict[str, Any]] = {}
    build_passed = False
    distinct_states = 0

    with tempfile.TemporaryDirectory(prefix=f"tlabench-{task.task_id}-") as raw:
        work = Path(raw)
        shutil.copytree(submission_root, work, dirs_exist_ok=True)
        _copy_tree_without_overwrite(
            task_root / "public", work, allow_identical=True
        )
        if (work / INTERFACE_MODULE).exists():
            raise ValidationFailure(
                f"submission file collides with the evaluator module: "
                f"{INTERFACE_MODULE}"
            )
        (work / INTERFACE_MODULE).write_text(
            _candidate_interface_module(interface), encoding="utf-8"
        )

        solution = toolchain.sany("Solution.tla", work)
        interface = toolchain.sany(INTERFACE_MODULE, work)
        build_passed = sany_succeeded(solution) and sany_succeeded(interface)
        gates.append(
            GateResult(
                gate=Gate.PACKAGE_BUILD,
                passed=build_passed,
                verdict="pass" if build_passed else "fail",
                checks_run=2,
                summary=(
                    "SANY accepted Solution and every required public name."
                    if build_passed
                    else "SANY rejected Solution or a required public name."
                ),
                diagnostics={
                    "solution_sany": {
                        "exit_code": solution.exit_code,
                        "timed_out": solution.timed_out,
                    },
                    "interface_sany": {
                        "exit_code": interface.exit_code,
                        "timed_out": interface.timed_out,
                    },
                },
            )
        )

        # The candidate names its own finite configuration. A candidate that
        # declares none has nothing to execute, so the gate fails.
        configuration = (
            manifest.configurations[0] if manifest.configurations else None
        )
        if build_passed and configuration is not None:
            result = toolchain.tlc(
                "Solution.tla",
                work,
                configuration,
                bound.timeout_seconds,
                workers=workers,
                check_deadlocks=task.source_record.check_deadlocks,
            )
            runs[configuration] = _tlc_summary(result)
            distinct_states = result.distinct_states or 0

    execution_passed = bool(runs) and all(
        run["exit_code"] == 0 and not run["timed_out"] for run in runs.values()
    )
    gates.append(
        GateResult(
            gate=Gate.EXECUTION,
            passed=execution_passed,
            verdict="pass" if execution_passed else "fail",
            checks_run=len(runs),
            summary=(
                "TLC terminated normally under the declared configuration."
                if execution_passed
                else "TLC did not terminate normally under a declared "
                "configuration."
            ),
            diagnostics=runs,
        )
    )

    # One distinct state is an empty or trivially stuttering candidate. It
    # admits no reachable step, so it proves nothing about the protocol.
    vacuity_passed = execution_passed and distinct_states > 1
    gates.append(
        GateResult(
            gate=Gate.NON_VACUITY,
            passed=vacuity_passed,
            verdict="pass" if vacuity_passed else "fail",
            checks_run=len(runs),
            summary=f"The candidate reached {distinct_states} distinct states.",
            diagnostics={"distinct_states": distinct_states},
        )
    )

    semantic: dict[str, Any] | None = None
    if build_passed:
        semantic = evaluate_task_semantics(
            task_root / "task.yaml",
            submission_root,
            contract_path,
            config_path,
            toolchain,
            package_root=task_root,
            timeout_seconds=semantic_timeout_seconds,
        )
    for gate, direction in SEMANTIC_DIRECTIONS.items():
        gates.append(_semantic_gate(gate, direction, semantic))

    blocked = [
        item.gate.value for item in gates if item.verdict == "infrastructure_error"
    ]
    return TaskResult(
        task_id=task.task_id,
        task_digest=directory_digest(task_root),
        submission_digest=directory_digest(submission_root),
        passed=all(item.verdict == "pass" for item in gates),
        infrastructure_error=", ".join(blocked) or None,
        gates=gates,
        metrics={"tlc_distinct_states": distinct_states},
        evaluator_version=__version__,
    )
