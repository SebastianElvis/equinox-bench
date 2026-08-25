"""Run source-derived negative controls through behavior comparison."""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path

import yaml

from tla_agent_bench.io import directory_digest, load_model
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.task_package import BEHAVIOR_CONFIG, SOURCE_ADAPTER, TASK_MANIFEST
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    load_behavior_contract,
    evaluate_task_behavior,
    source_closure_module_texts,
)
from tla_agent_bench.tla.controls import BehaviorControl, source_derived_control
from tla_agent_bench.tla.probe import pinned_toolchain


EXPECTED_VERDICTS = {
    BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR: {
        "required_behavior": ["behavior_mismatch"],
        "extra_behavior": ["pass"],
    },
    BehaviorControl.ADD_INITIAL_SHAPE_CHANGE: {
        "required_behavior": ["pass", "behavior_mismatch"],
        "extra_behavior": ["behavior_mismatch"],
    },
}


def _public_verdicts(result: dict[str, object]) -> dict[str, str | None]:
    checks = result.get("checks")
    if not isinstance(checks, dict):
        return {
            "required_behavior": None,
            "extra_behavior": None,
        }

    def verdict(direction: str) -> str | None:
        record = checks.get(direction)
        if not isinstance(record, dict):
            return None
        value = record.get("verdict")
        return value if isinstance(value, str) else None

    return {
        "required_behavior": verdict("source_behavior_in_candidate"),
        "extra_behavior": verdict("candidate_behavior_in_source"),
    }


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task", type=Path, nargs="+")
    parser.add_argument("--timeout-seconds", type=int, default=600)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--output", type=Path)


def run(args: argparse.Namespace) -> int:

    toolchain = pinned_toolchain()
    records = []
    task_roots = sorted(
        (path.resolve() for path in args.task), key=lambda path: path.name
    )
    for task_root in task_roots:
        task = load_model(task_root / TASK_MANIFEST, TaskSpec)
        source_path = task_root / "upstream" / task.source_record.root
        source = source_path.read_text(encoding="utf-8")
        contract_relative = SOURCE_ADAPTER
        config_relative = BEHAVIOR_CONFIG
        contract = load_behavior_contract(task_root, task_root / contract_relative)
        # A control is built from a rewrite of the pinned source. A source
        # module that a thin INSTANCE wrapper hides offers no definition to
        # rewrite, so the evaluator can build no control for it. Skip the task
        # rather than record an undetected control, because the control is a
        # diagnostic and never removes a task from the scored set.
        inherited_modules: list[str] = []
        try:
            inherited_modules = source_closure_module_texts(task, task_root)
            source_derived_control(
                source,
                contract,
                BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR,
                inherited_modules=inherited_modules,
            )
        except (OSError, ValueError) as exc:
            print(f"{task_root.name}: not-buildable ({exc})", flush=True)
            continue
        for control in BehaviorControl:
            expected = EXPECTED_VERDICTS[control]
            try:
                with tempfile.TemporaryDirectory(
                    prefix=f"tlabench-control-{task_root.name}-"
                ) as raw:
                    temporary = Path(raw)
                    package = temporary / "task"
                    candidate = temporary / "candidate"
                    shutil.copytree(task_root, package)
                    candidate.mkdir()
                    generated = source_derived_control(
                        source,
                        contract,
                        control,
                        inherited_modules=inherited_modules,
                    )
                    (candidate / "Solution.tla").write_text(
                        generated.candidate, encoding="utf-8"
                    )
                    control_contract = package / "hidden-eval-data/control-source-adapter.yaml"
                    control_contract.write_text(
                        yaml.safe_dump(
                            generated.contract.model_dump(mode="json"),
                            sort_keys=False,
                            width=100,
                        ),
                        encoding="utf-8",
                    )
                    result = evaluate_task_behavior(
                        package / TASK_MANIFEST,
                        candidate,
                        control_contract,
                        package / config_relative,
                        toolchain,
                        package_root=package,
                        timeout_seconds=args.timeout_seconds,
                        workers=args.workers,
                    )
                verdicts = _public_verdicts(result)
                detected = all(
                    verdicts.get(direction) in allowed
                    for direction, allowed in expected.items()
                )
                records.append(
                    {
                        "task": task_root.name,
                        "task_digest": directory_digest(task_root),
                        "control": control.value,
                        "expected_verdicts": expected,
                        "observed_verdicts": verdicts,
                        "detected": detected,
                        "comparison_method": result.get(
                            "comparison_method"
                        ),
                        "error": None,
                    }
                )
                print(
                    f"{task_root.name} {control.value}: "
                    f"{'detected' if detected else 'not detected'}",
                    flush=True,
                )
            except (OSError, RuntimeError, ValueError) as exc:
                records.append(
                    {
                        "task": task_root.name,
                        "task_digest": directory_digest(task_root),
                        "control": control.value,
                        "expected_verdicts": expected,
                        "observed_verdicts": {},
                        "detected": False,
                        "comparison_method": None,
                        "error": type(exc).__name__,
                    }
                )
                print(
                    f"{task_root.name} {control.value}: error",
                    flush=True,
                )

    payload = {
        "schema_version": "1.1",
        "kind": "source_derived_behavior_control_calibration",
        "timeout_seconds_per_direction": args.timeout_seconds,
        "workers": args.workers,
        "records": records,
    }
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output is None:
        print(text, end="")
    else:
        args.output.write_text(text, encoding="utf-8")
    return 0 if all(record["detected"] for record in records) else 2
