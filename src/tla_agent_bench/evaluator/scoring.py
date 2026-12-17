"""Score one saved candidate against the source module.

The source module is the TLA+ module that the task package imported from the
recorded revision. The evaluator uses this module as the scoring reference.

The evaluator applies five mandatory checks in this order:

1. ``package_build`` checks the package and uses SANY to parse ``Solution``.
2. ``execution`` runs TLC with the declared finite configuration.
3. ``multiple_state`` requires more than one distinct state.
4. ``required_behavior`` checks that the candidate includes all source behavior.
5. ``extra_behavior`` checks that the source includes all candidate behavior.

Checks 4 and 5 read the two comparison directions from
``tla_agent_bench.tla.behavior.evaluate_task_behavior``. That function compares the source
module with ``Solution``. It uses the behavior contract and finite
configuration in the task package.

A behavior comparison that uses its declared resource budget gets the verdict
``resource_limit``. This verdict fails the behavior gate. A broken evaluator
operation gets ``infrastructure_error``. It never counts against the candidate.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any

from .. import __version__
from ..interface import declared_interface, signature
from ..io import directory_digest, load_model
from ..models import DeclaredInterface, ModelConfiguration, ProcessResult, TaskSpec
from ..scored_profile import SCORED_EVALUATOR_PROFILE
from ..tla.behavior import evaluate_task_behavior, load_behavior_contract
from ..task_package import (
    BEHAVIOR_CONFIG as BEHAVIOR_CONFIG_PATH,
    SOURCE_ADAPTER as SOURCE_ADAPTER_PATH,
    TASK_FILES,
    TASK_MANIFEST,
)
from tla_toolkit.signatures import parse_signature_parameters
from tla_toolkit.semantics import Module, read_module
from tla_toolkit.toolchain import TlaToolchain, sany_succeeded
from .schema import Check, CheckResult, CheckVerdict, TaskResult
from .validation import (
    INTERFACE_MODULE_NAME,
    ValidationFailure,
    validate_submission,
    validate_task_package,
)

#: The task package files that hold the scoring reference.
SOURCE_ADAPTER = SOURCE_ADAPTER_PATH.as_posix()
BEHAVIOR_CONFIG = BEHAVIOR_CONFIG_PATH.as_posix()

#: The evaluator writes this module beside the candidate. It forces SANY to
#: resolve every required public name at its exact arity.
INTERFACE_MODULE = f"{INTERFACE_MODULE_NAME}.tla"

#: The comparison direction that supplies each behavior check.
BEHAVIOR_DIRECTIONS: dict[Check, str] = {
    Check.REQUIRED_BEHAVIOR: "source_behavior_in_candidate",
    Check.EXTRA_BEHAVIOR: "candidate_behavior_in_source",
}

#: The behavior verdicts that give a scored gate result. A resource limit is a
#: scored failure after the task passed its suitability controls. The legacy
#: `timeout` value stays readable as the same result.
_BEHAVIOR_VERDICTS: dict[str | None, CheckVerdict] = {
    "pass": "pass",
    "behavior_mismatch": "fail",
    "candidate_fault": "fail",
    "resource_limit": "resource_limit",
    "timeout": "resource_limit",
}

#: A candidate fault fails the gate like a behavior difference, but it is not
#: one: TLC stopped in the candidate before the comparison finished. Its
#: summary therefore names the fault and not a difference.
_RAW_VERDICT_SUMMARIES: dict[str, str] = {
    "candidate_fault": (
        "TLC could not evaluate the candidate under the comparison scope."
    ),
}

_BEHAVIOR_SUMMARIES: dict[CheckVerdict, str] = {
    "pass": "The source comparison agreed in this direction.",
    "fail": "The source comparison found a behavior difference.",
    "resource_limit": "The comparison used its declared resource limit.",
    "infrastructure_error": "The evaluator could not complete this comparison.",
}


def _candidate_interface_module(
    interface: DeclaredInterface,
    parameterized_constant_arities: dict[str, int] | None = None,
    *,
    level_probes: tuple[str, str] | None = None,
) -> str:
    """Force SANY to resolve every required public name at its exact arity.

    An action and an operator carry a declared signature, so this module
    repeats that signature. It adds no type and no description, because the
    task package declares neither for these names.

    `level_probes` names the initial predicate and the next-state action
    that the behavior comparison uses. SANY then also checks their levels.
    It rejects a prime on an expression that already contains a prime or a
    temporal operator, and it rejects ENABLED on a temporal formula. The
    execution check runs the specification that the candidate configuration
    names, so it can miss such a definition.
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
            name, declared_parameters = parse_signature_parameters(value)
            parameters = [
                f"TlaAgentBenchReservedParameter{index}"
                for index in range(1, len(declared_parameters) + 1)
            ]
            # An operator parameter such as `P(_)` keeps its arity in the
            # probe head and passes by name in the reference.
            probe = signature(
                f"TlaAgentBenchReserved{label}_{name}",
                [
                    parameter + declared[declared.index("(") :]
                    if "(" in declared
                    else parameter
                    for parameter, declared in zip(parameters, declared_parameters)
                ],
            )
            reference = signature(name, parameters)
            lines.append(f"{probe} == {reference}")
    for name, arity in sorted((parameterized_constant_arities or {}).items()):
        parameters = [
            f"TlaAgentBenchReservedParameter{index}"
            for index in range(1, arity + 1)
        ]
        constant_signature = f"{name}({', '.join(parameters)})"
        lines.append(
            f"TlaAgentBenchReservedConstant_{constant_signature} == "
            f"{constant_signature}"
        )
    if interface.variables:
        lines.append(
            "TlaAgentBenchReservedObservableVariables == <<"
            + ", ".join(interface.variables)
            + ">>"
        )
    if level_probes is not None:
        init_operator, next_operator = level_probes
        lines.append(f"TlaAgentBenchReservedInitLevel == ({init_operator})'")
        lines.append(f"TlaAgentBenchReservedNextLevel == ENABLED ({next_operator})")
    lines.extend(["", "=" * 64, ""])
    return "\n".join(lines)


def _candidate_contract_errors(
    interface: DeclaredInterface,
    module: Module,
    *,
    required_constants: list[str] | None = None,
    bound_constants: list[str] | None = None,
) -> list[str]:
    """Return candidate declaration-kind errors from the SANY module.

    A candidate can add helper definitions and auxiliary state variables. It
    cannot add a configuration constant or change a required operator into a
    constant. Such a module can pass a use-site SANY check but cannot share the
    finite behavior configuration with the source module. A name in
    `bound_constants` is an exception. The configuration binds it, and the
    wrapper binds it whether the candidate declares it or defines it. Each
    observable variable of the interface must also be a state variable of the
    candidate. A definition with that name passes SANY, but the behavior
    comparison needs the variable.
    """

    expected_constants = set(
        interface.constants if required_constants is None else required_constants
    )
    candidate_constants = set(module.constants)
    required_operators = {
        parse_signature_parameters(value)[0]
        for value in [*interface.actions, *interface.operators]
    }
    missing_constants = sorted(expected_constants - candidate_constants)
    extra_constants = sorted(
        candidate_constants - expected_constants - set(bound_constants or ())
    )
    operator_constants = sorted(required_operators & candidate_constants)
    non_variable_observables = sorted(
        set(interface.variables) - set(module.variables)
    )
    errors: list[str] = []
    if missing_constants:
        errors.append(
            "missing required constants: " + ", ".join(missing_constants)
        )
    if extra_constants:
        errors.append("extra candidate constants: " + ", ".join(extra_constants))
    if operator_constants:
        errors.append(
            "required operators declared as constants: "
            + ", ".join(operator_constants)
        )
    if non_variable_observables:
        errors.append(
            "observable variables not declared as variables: "
            + ", ".join(non_variable_observables)
        )
    return errors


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


def behavior_reference(task_root: Path) -> tuple[Path, Path]:
    """Return the behavior contract and the finite configuration.

    Report an error if either file is missing. A package without both files
    has no scoring reference.
    """

    # `evaluate_task_behavior` reads a path that is absolute or relative to
    # the package root, so resolve both here.
    contract = (task_root / SOURCE_ADAPTER).resolve()
    config = (task_root / BEHAVIOR_CONFIG).resolve()
    missing = [
        name
        for name, path in ((SOURCE_ADAPTER, contract), (BEHAVIOR_CONFIG, config))
        if not path.is_file()
    ]
    if missing:
        raise ValidationFailure(
            "the task package omits the scoring reference: " + ", ".join(missing)
        )
    return contract, config


def execution_configuration(task: TaskSpec) -> ModelConfiguration:
    """Return the small configuration that bounds the execution check."""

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


def _behavior_check(
    check: Check, direction: str, behavior: dict[str, Any] | None
) -> CheckResult:
    """Convert one direction of the source comparison to one check result.

    A candidate that SANY rejects reaches no comparison. That failure belongs
    to the candidate. An absent or unknown direction record instead means the
    evaluator could not produce a record, which is an infrastructure error.
    An explicit resource-limit record is a scored gate failure.
    """

    if behavior is None:
        return CheckResult(
            check=check,
            passed=False,
            verdict="fail",
            checks_run=0,
            summary="The package did not build, so no comparison ran.",
        )
    checks = behavior.get("checks")
    record = checks.get(direction) if isinstance(checks, dict) else None
    raw = record.get("verdict") if isinstance(record, dict) else None
    verdict = _BEHAVIOR_VERDICTS.get(raw, "infrastructure_error")
    return CheckResult(
        check=check,
        passed=verdict == "pass",
        verdict=verdict,
        checks_run=1,
        summary=_RAW_VERDICT_SUMMARIES.get(raw, _BEHAVIOR_SUMMARIES[verdict])
        if isinstance(raw, str)
        else _BEHAVIOR_SUMMARIES[verdict],
        diagnostics=record if isinstance(record, dict) else {},
    )


def score_task(
    task_root: Path,
    submission_root: Path,
    toolchain: TlaToolchain,
    *,
    workers: int = SCORED_EVALUATOR_PROFILE.workers,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
) -> TaskResult:
    """Apply the five mandatory checks to one saved candidate."""

    task = validate_task_package(task_root)
    manifest = validate_submission(task_root, submission_root)
    interface = declared_interface(task_root)
    if interface is None:
        raise ValidationFailure("the task package declares no observable interface")
    contract_path, config_path = behavior_reference(task_root)
    contract = load_behavior_contract(task_root, contract_path)
    bound = execution_configuration(task)

    checks: list[CheckResult] = []
    runs: dict[str, dict[str, Any]] = {}
    build_passed = False
    distinct_states = 0

    with tempfile.TemporaryDirectory(prefix=f"tlabench-{task.task_id}-") as raw:
        work = Path(raw)
        shutil.copytree(submission_root, work, dirs_exist_ok=True)
        _copy_tree_without_overwrite(
            task_root / TASK_FILES, work, allow_identical=True
        )
        if (work / INTERFACE_MODULE).exists():
            raise ValidationFailure(
                f"submission file collides with the evaluator module: "
                f"{INTERFACE_MODULE}"
            )
        (work / INTERFACE_MODULE).write_text(
            _candidate_interface_module(
                interface,
                contract.parameterized_constant_arities,
                level_probes=(
                    "!".join(
                        contract.wrapper_init_operator_path
                        or [contract.init_operator]
                    ),
                    "!".join(
                        contract.wrapper_next_operator_path
                        or [contract.next_operator]
                    ),
                ),
            ),
            encoding="utf-8",
        )

        solution = toolchain.sany("Solution.tla", work)
        interface_result = toolchain.sany(INTERFACE_MODULE, work)
        contract_errors: list[str] = []
        if sany_succeeded(solution) and sany_succeeded(interface_result):
            search_paths = tuple(
                dict.fromkeys(path.parent for path in sorted(work.rglob("*.tla")))
            )
            candidate_module = read_module(
                work / "Solution.tla",
                search_paths=search_paths,
            ).root_module()
            contract_errors = _candidate_contract_errors(
                interface,
                candidate_module,
                required_constants=[
                    *contract.constants,
                    *contract.exported_constant_substitutions,
                ],
                bound_constants=[
                    *contract.nullary_operator_overrides,
                    *contract.exported_operator_substitutions,
                ],
            )
        build_passed = (
            sany_succeeded(solution)
            and sany_succeeded(interface_result)
            and not contract_errors
        )
        checks.append(
            CheckResult(
                check=Check.PACKAGE_BUILD,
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
                        "exit_code": interface_result.exit_code,
                        "timed_out": interface_result.timed_out,
                    },
                    "contract_errors": contract_errors,
                },
            )
        )

        # The submission contract requires exactly one finite configuration.
        configuration = manifest.configurations[0]
        if build_passed:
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
    checks.append(
        CheckResult(
            check=Check.EXECUTION,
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
    # includes no reachable step, so it proves nothing about the protocol.
    vacuity_passed = execution_passed and distinct_states > 1
    checks.append(
        CheckResult(
            check=Check.MULTIPLE_STATE,
            passed=vacuity_passed,
            verdict="pass" if vacuity_passed else "fail",
            checks_run=len(runs),
            summary=f"The candidate reached {distinct_states} distinct states.",
            diagnostics={"distinct_states": distinct_states},
        )
    )

    behavior: dict[str, Any] | None = None
    if build_passed:
        behavior = evaluate_task_behavior(
            task_root / TASK_MANIFEST,
            submission_root,
            contract_path,
            config_path,
            toolchain,
            package_root=task_root,
            timeout_seconds=behavior_timeout_seconds,
            workers=workers,
        )
    for check, direction in BEHAVIOR_DIRECTIONS.items():
        checks.append(_behavior_check(check, direction, behavior))

    blocked = [
        item.check.value for item in checks if item.verdict == "infrastructure_error"
    ]
    return TaskResult(
        task_id=task.task_id,
        task_digest=directory_digest(task_root),
        submission_digest=directory_digest(
            submission_root,
            include_runtime_artifacts=True,
        ),
        passed=all(item.verdict == "pass" for item in checks),
        infrastructure_error=", ".join(blocked) or None,
        checks=checks,
        metrics={"tlc_distinct_states": distinct_states},
        evaluator_version=__version__,
    )
