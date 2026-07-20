from __future__ import annotations

import re
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path

from . import __version__
from .io import directory_digest, load_model
from .models import (
    CheckSpec,
    ExpectedOutcome,
    Gate,
    GateResult,
    PrivateTaskSpec,
    SubmissionMode,
    TaskSpec,
    TaskResult,
)
from .toolchain import TlaToolchain, sany_succeeded
from .traces import (
    TraceCorpus,
    TraceWitness,
    generate_trace_config,
    generate_trace_monitor,
    trace_module_name,
)
from .validation import ValidationFailure, validate_submission, validate_task_package


def _positive_trace_action_counts(
    witness: TraceWitness, completed: bool
) -> dict[str, int]:
    """Count actions proved reachable by one completed positive trace.

    TLC sometimes attributes a parameterized action under its enclosing
    ``Next`` expression, so raw coverage cannot reliably recover the operator
    name. A completed positive trace is stronger evidence: its monitor can
    advance only by executing every named action in order. Negative, failed,
    or incomplete traces provide no reachability evidence.
    """
    if witness.kind != "positive" or not completed:
        return {}
    counts: dict[str, int] = defaultdict(int)
    for step in witness.steps:
        counts[step.action] += 1
    return dict(counts)


def _deterministic_distinct_states(
    checks: list[tuple[CheckSpec | None, bool, dict]],
) -> int:
    """Sum only completed exhaustive TLC explorations.

    Parallel worker scheduling changes how many states TLC explores before it
    reports a counterexample. Partial counterexample counts are useful in
    private diagnostics, but cannot contribute to a reproducible public
    metric. Seeded simulations are excluded because they are not exhaustive
    state-space sizes.
    """
    return sum(
        int(diagnostic.get("distinct_states") or 0)
        for _, _, diagnostic in checks
        if diagnostic.get("exit_code") == 0
        and not diagnostic.get("timed_out", False)
        and diagnostic.get("strategy", "exhaustive") == "exhaustive"
    )


def _rename_tla_module(source: str, module_name: str) -> str:
    rewritten, count = re.subn(
        r"(----+\s*MODULE\s+)[A-Za-z][A-Za-z0-9_]*(\s*----+)",
        rf"\g<1>{module_name}\g<2>",
        source,
        count=1,
    )
    if count != 1:
        raise ValidationFailure("private oracle has no valid TLA+ module declaration")
    return rewritten


def _oracle_refinement_module(observable_variables: list[str]) -> str:
    substitutions = ", ".join(f"{name} <- {name}" for name in observable_variables)
    instance = "O == INSTANCE Oracle"
    if substitutions:
        instance += f" WITH {substitutions}"
    variable_tuple = (
        "<<" + ", ".join(observable_variables) + ">>"
        if observable_variables
        else "<<>>"
    )
    return "\n".join(
        [
            "---------------- MODULE OracleRefinement ----------------",
            "EXTENDS Solution",
            "",
            instance,
            f"observableVars == {variable_tuple}",
            "RefinesOracle == O!Init /\\ [][O!Next]_observableVars",
            "",
            "=" * 64,
            "",
        ]
    )


def _declared_tla_variables(source: str) -> set[str] | None:
    """Read ordinary top-level VARIABLE(S) declarations conservatively.

    Returning ``None`` means the declaration shape is not simple enough for the
    reverse-refinement check. The submission remains eligible for projected
    witness checks in that case.
    """
    variables: set[str] = set()
    lines = source.splitlines()
    index = 0
    found = False
    while index < len(lines):
        match = re.match(r"^\s*VARIABLES?\s+(.+)$", lines[index])
        if not match:
            index += 1
            continue
        found = True
        declaration = match.group(1)
        index += 1
        while index < len(lines) and re.match(r"^\s+", lines[index]):
            declaration += " " + lines[index].strip()
            index += 1
        if not re.fullmatch(
            r"[A-Za-z][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z][A-Za-z0-9_]*)*",
            declaration.strip(),
        ):
            return None
        variables.update(
            token.strip() for token in declaration.split(",") if token.strip()
        )
    return variables if found else None


def _rewrite_hidden_vars(source: str, declared_variables: set[str]) -> str:
    """Make curator temporal fixtures stutter over the candidate's full state."""
    variable_tuple = "<<" + ", ".join(sorted(declared_variables)) + ">>"
    return re.sub(
        r"(?ms)^HiddenVars\s*==\s*<<.*?>>",
        f"HiddenVars == {variable_tuple}",
        source,
        count=1,
    )


def _candidate_inclusion_module(observable_variables: list[str]) -> str:
    substitutions = ", ".join(f"{name} <- {name}" for name in observable_variables)
    instance = "C == INSTANCE Candidate"
    if substitutions:
        instance += f" WITH {substitutions}"
    variable_tuple = (
        "<<" + ", ".join(observable_variables) + ">>"
        if observable_variables
        else "<<>>"
    )
    return "\n".join(
        [
            "--------------- MODULE CandidateInclusion ---------------",
            "EXTENDS Oracle",
            "",
            instance,
            f"observableVars == {variable_tuple}",
            "IncludesCandidate == C!Init /\\ [][C!Next]_observableVars",
            "",
            "=" * 64,
            "",
        ]
    )


def _candidate_interface_module(task: TaskSpec) -> str:
    """Force SANY to resolve every required public name at its exact arity."""

    variables = [item.name for item in task.observable.variables]
    lines = [
        "--------------- MODULE CandidateInterface ---------------",
        "EXTENDS Solution",
        "",
    ]
    for action in task.observable.actions:
        suffix = (
            f"({', '.join(action.parameters)})"
            if action.parameters
            else ""
        )
        lines.append(
            f"TlaAgentBenchReservedAction_{action.name}{suffix} == "
            f"{action.name}{suffix}"
        )
    for operator in task.observable.required_operators:
        lines.append(
            f"TlaAgentBenchReservedOperator_{operator} == {operator}"
        )
    if variables:
        lines.append(
            "TlaAgentBenchReservedObservableVariables == <<"
            + ", ".join(variables)
            + ">>"
        )
    lines.extend(["", "=" * 64, ""])
    return "\n".join(lines)


def _oracle_refinement_config(source: Path) -> str:
    directive = re.compile(
        r"^\s*(SPECIFICATION|INVARIANT|PROPERTY|CHECK_DEADLOCK)\b"
    )
    retained = [
        line
        for line in source.read_text(encoding="utf-8").splitlines()
        if not directive.match(line)
    ]
    return "\n".join(
        [
            *retained,
            "SPECIFICATION Spec",
            "PROPERTY RefinesOracle",
            "CHECK_DEADLOCK FALSE",
            "",
        ]
    )


def _outcome_matches(check: CheckSpec, exit_code: int | None, output: str) -> bool:
    if exit_code is None:
        return False
    markers = {
        ExpectedOutcome.INVARIANT_VIOLATION: (
            "Invariant",
            "is violated",
        ),
        ExpectedOutcome.TEMPORAL_VIOLATION: (
            "Temporal properties were violated",
            "Temporal property",
        ),
        ExpectedOutcome.DEADLOCK: ("Deadlock reached",),
    }
    if check.expected == ExpectedOutcome.SUCCESS:
        matched = exit_code == 0
    elif check.expected == ExpectedOutcome.FAILURE:
        matched = exit_code != 0
    else:
        matched = exit_code != 0 and any(marker in output for marker in markers[check.expected])
    if not all(re.search(pattern, output, re.MULTILINE) for pattern in check.required_output):
        return False
    if any(re.search(pattern, output, re.MULTILINE) for pattern in check.forbidden_output):
        return False
    return matched


def _copy_tree_without_overwrite(
    source: Path,
    destination: Path,
    *,
    allow_identical: bool = False,
) -> None:
    for path in source.rglob("*"):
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


def refinement_timeout_seconds(small_timeout_seconds: int) -> int:
    """Budget evaluator-generated two-model compositions separately."""

    return 2 * small_timeout_seconds


def score_task(
    task_root: Path,
    submission_root: Path,
    toolchain: TlaToolchain,
    *,
    workers: int = 1,
    validate_evidence: bool = True,
) -> TaskResult:
    task = validate_task_package(
        task_root,
        require_private=True,
        require_evidence=validate_evidence,
    )
    manifest = validate_submission(task, submission_root)
    private = load_model(task_root / "private" / "checks.yaml", PrivateTaskSpec)
    results: dict[Gate, list[tuple[CheckSpec | None, bool, dict]]] = defaultdict(list)
    observed_actions: dict[str, int] = defaultdict(int)

    with tempfile.TemporaryDirectory(prefix=f"tlabench-{task.task_id}-") as raw:
        work = Path(raw)
        shutil.copytree(submission_root, work, dirs_exist_ok=True)
        _copy_tree_without_overwrite(
            task_root / "public",
            work,
            allow_identical=True,
        )
        _copy_tree_without_overwrite(
            task_root / "private",
            work,
        )

        candidate_source = (work / "Solution.tla").read_text(encoding="utf-8")
        declared_variables = _declared_tla_variables(candidate_source)
        if declared_variables is not None:
            for module_path in work.glob("*.tla"):
                if module_path.name == "Solution.tla":
                    continue
                source = module_path.read_text(encoding="utf-8")
                rewritten = _rewrite_hidden_vars(source, declared_variables)
                if rewritten != source:
                    module_path.write_text(rewritten, encoding="utf-8")

        if manifest.mode == SubmissionMode.PLUSCAL:
            translated = toolchain.translate_pluscal("Solution.tla", work)
            results[Gate.PACKAGE_BUILD].append(
                (
                    None,
                    translated.exit_code == 0 and not translated.timed_out,
                    {"translator_exit": translated.exit_code, "timed_out": translated.timed_out},
                )
            )

        parsed = toolchain.sany("Solution.tla", work)
        results[Gate.PACKAGE_BUILD].append(
            (
                None,
                sany_succeeded(parsed),
                {"sany_exit": parsed.exit_code, "timed_out": parsed.timed_out},
            )
        )
        (work / "CandidateInterface.tla").write_text(
            _candidate_interface_module(task),
            encoding="utf-8",
        )
        interface = toolchain.sany("CandidateInterface.tla", work)
        results[Gate.PACKAGE_BUILD].append(
            (
                None,
                sany_succeeded(interface),
                {
                    "interface_sany_exit": interface.exit_code,
                    "timed_out": interface.timed_out,
                },
            )
        )

        oracle_source = task_root / "private" / "oracle" / "Solution.tla"
        if oracle_source.is_file():
            observable_variables = [
                variable.name for variable in task.observable.variables
            ]
            (work / "Oracle.tla").write_text(
                _rename_tla_module(
                    oracle_source.read_text(encoding="utf-8"),
                    "Oracle",
                ),
                encoding="utf-8",
            )
            oracle_text = oracle_source.read_text(encoding="utf-8")
            oracle_variables = _declared_tla_variables(oracle_text)
            if oracle_variables is None:
                raise ValidationFailure(
                    "private oracle uses unsupported variable declarations"
                )
            small = next(item for item in task.configurations if item.kind == "small")
            oracle_auxiliary = oracle_variables - set(observable_variables)
            if oracle_auxiliary:
                results[Gate.OVER_SPECIFICATION].append(
                    (
                        None,
                        True,
                        {
                            "oracle_refinement": False,
                            "skipped": "oracle_auxiliary_state",
                            "oracle_auxiliary_variables": len(oracle_auxiliary),
                        },
                    )
                )
            else:
                (work / "OracleRefinement.tla").write_text(
                    _oracle_refinement_module(observable_variables),
                    encoding="utf-8",
                )
                (work / "OracleRefinement.cfg").write_text(
                    _oracle_refinement_config(task_root / small.config),
                    encoding="utf-8",
                )
                process = toolchain.tlc(
                    "OracleRefinement.tla",
                    work,
                    "OracleRefinement.cfg",
                    refinement_timeout_seconds(small.timeout_seconds),
                    workers=workers,
                    check_deadlocks=False,
                )
                passed = (
                    not process.timed_out
                    and process.exit_code == 0
                    and (
                        small.max_states is None
                        or (process.distinct_states or 0) <= small.max_states
                    )
                )
                results[Gate.OVER_SPECIFICATION].append(
                    (
                        None,
                        passed,
                        {
                            "oracle_refinement": True,
                            "exit_code": process.exit_code,
                            "timed_out": process.timed_out,
                            "duration_seconds": round(process.duration_seconds, 3),
                            "states_found": process.states_found,
                            "distinct_states": process.distinct_states,
                        },
                    )
                )

            if declared_variables == set(observable_variables):
                (work / "Candidate.tla").write_text(
                    _rename_tla_module(candidate_source, "Candidate"),
                    encoding="utf-8",
                )
                (work / "CandidateInclusion.tla").write_text(
                    _candidate_inclusion_module(observable_variables),
                    encoding="utf-8",
                )
                (work / "CandidateInclusion.cfg").write_text(
                    _oracle_refinement_config(task_root / small.config).replace(
                        "PROPERTY RefinesOracle",
                        "PROPERTY IncludesCandidate",
                    ),
                    encoding="utf-8",
                )
                process = toolchain.tlc(
                    "CandidateInclusion.tla",
                    work,
                    "CandidateInclusion.cfg",
                    refinement_timeout_seconds(small.timeout_seconds),
                    workers=workers,
                    check_deadlocks=False,
                )
                passed = (
                    not process.timed_out
                    and process.exit_code == 0
                    and (
                        small.max_states is None
                        or (process.distinct_states or 0) <= small.max_states
                    )
                )
                results[Gate.UNDER_SPECIFICATION].append(
                    (
                        None,
                        passed,
                        {
                            "reverse_oracle_refinement": True,
                            "exit_code": process.exit_code,
                            "timed_out": process.timed_out,
                            "duration_seconds": round(process.duration_seconds, 3),
                            "states_found": process.states_found,
                            "distinct_states": process.distinct_states,
                        },
                    )
                )

        for check in private.checks:
            process = toolchain.tlc(
                check.module,
                work,
                check.config,
                check.timeout_seconds,
                workers=workers,
                coverage=check.gate == Gate.EXECUTION,
                simulation_seed=check.seed if check.strategy == "simulate" else None,
                simulation_traces=check.simulation_traces,
                simulation_depth=check.simulation_depth,
                check_deadlocks=check.check_deadlocks,
            )
            output = process.stdout + "\n" + process.stderr
            passed = (
                not process.timed_out
                and _outcome_matches(check, process.exit_code, output)
                and (check.max_states is None or (process.distinct_states or 0) <= check.max_states)
            )
            results[check.gate].append(
                (
                    check,
                    passed,
                    {
                        "exit_code": process.exit_code,
                        "timed_out": process.timed_out,
                        "duration_seconds": round(process.duration_seconds, 3),
                        "states_found": process.states_found,
                        "distinct_states": process.distinct_states,
                        "action_counts": process.action_counts,
                        "strategy": check.strategy,
                        "seed": check.seed,
                    },
                )
            )
            if check.gate == Gate.EXECUTION:
                for name, count in process.action_counts.items():
                    observed_actions[name] += count

        trace_path = task_root / "private" / "traces.yaml"
        if trace_path.is_file():
            corpus = load_model(trace_path, TraceCorpus)
            configurations = {item.kind: item for item in task.configurations}
            variables = [variable.name for variable in task.observable.variables]
            kind_indexes: dict[str, int] = defaultdict(int)
            for witness in corpus.witnesses:
                kind_indexes[witness.kind] += 1
                index = kind_indexes[witness.kind]
                module_name = trace_module_name(witness.witness_id)
                module_file = f"{module_name}.tla"
                config_file = f"{module_name}.cfg"
                (work / module_file).write_text(
                    generate_trace_monitor(module_name, variables, witness),
                    encoding="utf-8",
                )
                task_config = configurations[witness.config]
                public_config = task_root / task_config.config
                (work / config_file).write_text(
                    generate_trace_config(public_config, witness),
                    encoding="utf-8",
                )
                process = toolchain.tlc(
                    module_file,
                    work,
                    config_file,
                    task_config.timeout_seconds,
                    workers=workers,
                    check_deadlocks=False,
                )
                output = process.stdout + "\n" + process.stderr
                completed = (
                    process.exit_code == 12
                    and "Invariant TraceNotCompleted is violated" in output
                )
                passed = (
                    not process.timed_out
                    and (completed if witness.kind == "positive" else process.exit_code == 0)
                )
                for name, count in _positive_trace_action_counts(
                    witness, passed and completed
                ).items():
                    observed_actions[name] += count
                gate = (
                    Gate.POSITIVE_INCLUSION
                    if witness.kind == "positive"
                    else Gate.NEGATIVE_EXCLUSION
                )
                results[gate].append(
                    (
                        None,
                        passed,
                        {
                            "trace_check": f"{witness.kind}-{index:03d}",
                            "exit_code": process.exit_code,
                            "timed_out": process.timed_out,
                            "duration_seconds": round(process.duration_seconds, 3),
                            "states_found": process.states_found,
                            "distinct_states": process.distinct_states,
                        },
                    )
                )

        missing_actions = [
            name
            for name in private.expected_action_coverage
            if observed_actions.get(name, 0) == 0
        ]
        results[Gate.NON_VACUITY].append(
            (
                None,
                not missing_actions,
                {
                    "required_action_coverage": dict(observed_actions),
                    "unreached_actions": missing_actions,
                },
            )
        )

    gate_results: list[GateResult] = []
    total_states = 0
    for gate in Gate:
        checks = results.get(gate, [])
        passed = bool(checks) and all(item[1] for item in checks)
        if not checks:
            summary = "No evaluator check was configured; mandatory gate fails."
        else:
            summary = f"{sum(item[1] for item in checks)}/{len(checks)} checks passed."
        diagnostics = {
            (item[0].id if item[0] else f"builtin-{index}"): item[2]
            for index, item in enumerate(checks)
        }
        total_states += _deterministic_distinct_states(checks)
        gate_results.append(
            GateResult(
                gate=gate,
                passed=passed,
                checks_run=len(checks),
                summary=summary,
                diagnostics=diagnostics,
            )
        )
    return TaskResult(
        task_id=task.task_id,
        task_digest=directory_digest(task_root),
        submission_digest=directory_digest(submission_root),
        passed=all(gate.passed for gate in gate_results),
        gates=gate_results,
        metrics={"tlc_distinct_states": total_states},
        evaluator_version=__version__,
    )
