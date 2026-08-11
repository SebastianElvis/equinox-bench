"""Run source-derived positive controls through behavior comparison."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from tla_agent_bench.io import directory_digest, load_model
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.task_package import BEHAVIOR_CONFIG, SOURCE_ADAPTER, TASK_MANIFEST
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    evaluate_task_behavior,
    rewrite_source_as_candidate,
)
from tla_agent_bench.tla.modules import dependency_closure
from tla_agent_bench.tla.probe import pinned_toolchain


def _inherited_modules(task_root: Path, task: TaskSpec) -> list[str]:
    """Return the text of every module the source root extends.

    The rewriter reads operator arities from these, because a source root
    reaches an operator through EXTENDS as readily as it defines one.
    """

    checkout = task_root / "upstream"
    root = (checkout / task.source_record.root).resolve()
    return [
        path.read_text(encoding="utf-8")
        for path in dependency_closure(
            checkout,
            task.source_record.root,
            module_search_paths=task.source_record.module_search_paths,
        )
        if path.resolve() != root
    ]


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task", type=Path, nargs="+")
    parser.add_argument("--timeout-seconds", type=int, default=600)
    # The reference check runs one direction at a time, so one TLC process
    # holds this heap alone.
    parser.add_argument("--max-heap-gb", type=int, default=48)
    parser.add_argument("--output", type=Path)


def run(args: argparse.Namespace) -> int:

    toolchain = pinned_toolchain(max_heap_gb=args.max_heap_gb)
    records = []
    for raw_task_root in args.task:
        task_root = raw_task_root.resolve()
        contract_path = task_root / SOURCE_ADAPTER
        config_path = task_root / BEHAVIOR_CONFIG
        contract = load_model(contract_path, ObservableBehaviorContract)
        task = load_model(task_root / TASK_MANIFEST, TaskSpec)
        source_path = task_root / "upstream" / task.source_record.root
        # A source module that a thin INSTANCE wrapper hides offers no
        # definition to rewrite, so the evaluator cannot build a control for
        # it. That is a property of the rewriter, not of the task, so record
        # it apart from a control that was built and then failed.
        try:
            candidate_text = rewrite_source_as_candidate(
                source_path.read_text(encoding="utf-8"),
                contract,
                inherited_modules=_inherited_modules(task_root, task),
            )
        except (OSError, ValueError) as exc:
            records.append(
                {
                    "task": task_root.name,
                    "task_digest": directory_digest(task_root),
                    "buildable": False,
                    "behavior_pass": None,
                    "behavior_equivalence_assessed": False,
                    "checks": {},
                    "comparison_method": None,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            print(f"{task_root.name}: not-buildable", flush=True)
            continue
        try:
            with tempfile.TemporaryDirectory(
                prefix=f"tlabench-reference-{task_root.name}-"
            ) as raw:
                candidate = Path(raw)
                (candidate / "Solution.tla").write_text(
                    candidate_text, encoding="utf-8"
                )
                result = evaluate_task_behavior(
                    task_root / TASK_MANIFEST,
                    candidate,
                    contract_path,
                    config_path,
                    toolchain,
                    timeout_seconds=args.timeout_seconds,
                )
            records.append(
                {
                    "task": task_root.name,
                    "task_digest": directory_digest(task_root),
                    "buildable": True,
                    "behavior_pass": result["behavior_pass"],
                    "behavior_equivalence_assessed": result[
                        "behavior_equivalence_assessed"
                    ],
                    "checks": {
                        name: check["verdict"]
                        for name, check in result["checks"].items()
                    },
                    "comparison_method": result["comparison_method"],
                    "error": None,
                }
            )
            print(
                f"{task_root.name}: "
                f"{'pass' if result['behavior_pass'] is True else 'not-pass'}",
                flush=True,
            )
        except (OSError, RuntimeError, ValueError) as exc:
            records.append(
                {
                    "task": task_root.name,
                    "task_digest": directory_digest(task_root),
                    "buildable": True,
                    "behavior_pass": None,
                    "behavior_equivalence_assessed": False,
                    "checks": {},
                    "comparison_method": None,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            print(f"{task_root.name}: error", flush=True)

    payload = {
        "schema_version": "1.0",
        "kind": "source_derived_reference_candidate_calibration",
        "timeout_seconds_per_direction": args.timeout_seconds,
        "records": records,
    }
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output is None:
        print(text, end="")
    else:
        args.output.write_text(text, encoding="utf-8")
    # The control is a diagnostic, not an admission gate, so a task the
    # rewriter cannot reach does not fail the run. A control that was built and
    # then did not pass still exits non-zero, because that is a defect to
    # investigate.
    return (
        0
        if all(
            record["behavior_pass"] is True
            for record in records
            if record["buildable"]
        )
        else 2
    )
