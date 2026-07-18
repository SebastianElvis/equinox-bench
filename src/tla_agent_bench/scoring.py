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
    TaskResult,
)
from .toolchain import TlaToolchain
from .traces import (
    TraceCorpus,
    generate_trace_config,
    generate_trace_monitor,
    trace_module_name,
)
from .validation import ValidationFailure, validate_submission, validate_task_package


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


def _copy_tree_without_overwrite(source: Path, destination: Path) -> None:
    for path in source.rglob("*"):
        if not path.is_file():
            continue
        target = destination / path.relative_to(source)
        if target.exists():
            raise ValidationFailure(f"private evaluator file collides with submission: {target.name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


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
        _copy_tree_without_overwrite(task_root / "public", work)
        _copy_tree_without_overwrite(
            task_root / "private",
            work,
        )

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
                parsed.exit_code == 0 and not parsed.timed_out,
                {"sany_exit": parsed.exit_code, "timed_out": parsed.timed_out},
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
        total_states += sum(
            int(item[2].get("distinct_states") or 0)
            for item in checks
        )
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
