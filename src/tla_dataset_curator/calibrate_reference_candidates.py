"""Run source-derived positive controls through behavior comparison."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import yaml

from tla_agent_bench.evaluator import resolve_control_image, score_in_docker
from tla_agent_bench.io import directory_digest, load_model
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.scored_profile import SCORED_EVALUATOR_PROFILE
from tla_agent_bench.scored_profile import evaluator_code_sha256
from tla_agent_bench.task_package import (
    BEHAVIOR_CONFIG,
    BOUNDED_BEHAVIOR_COMPARISON,
    SOURCE_ADAPTER,
    TASK_MANIFEST,
)
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    evaluate_task_behavior,
    rewrite_source_as_candidate,
    source_closure_module_texts,
)
from tla_agent_bench.tla.probe import pinned_toolchain
from tla_dataset_curator.behavior_suitability import (
    BehaviorComparisonChecks,
    BoundedBehaviorComparisonRecord,
    behavior_comparison_inputs,
    current_provenance,
    stage_control_task,
    write_control_submission,
)


ROOT = Path(__file__).resolve().parents[2]
_SOURCE_COMMIT = re.compile(r"[0-9a-f]{40}")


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
    # The reference check runs one TLC process at a time. Each process uses the
    # same heap as official scoring.
    parser.add_argument(
        "--max-heap-gb",
        type=int,
        default=SCORED_EVALUATOR_PROFILE.java_heap_gb,
    )
    parser.add_argument("--evaluator-image", default="tla-agent-bench:local")
    parser.add_argument(
        "--write-property-records",
        action="store_true",
        help="write strict suitability evidence with the scored Docker profile",
    )
    parser.add_argument("--output", type=Path)


def _control_checks(result: dict) -> BehaviorComparisonChecks:
    """Read all gates that establish a valid positive control."""

    checks = {
        item.get("check"): item
        for item in result.get("checks", [])
        if isinstance(item, dict)
    }

    def gate_verdict(name: str) -> str:
        check = checks.get(name)
        return str(check.get("verdict") if check is not None else None)

    def behavior_verdict(name: str) -> str:
        check = checks.get(name)
        verdict = check.get("verdict") if check is not None else None
        if (
            verdict == "fail"
            and check is not None
            and check.get("checks_run") == 0
        ):
            return "not_run"
        return "behavior_mismatch" if verdict == "fail" else str(verdict)

    return BehaviorComparisonChecks(
        package_build=gate_verdict("package_build"),
        execution=gate_verdict("execution"),
        multiple_state=gate_verdict("multiple_state"),
        required_behavior=behavior_verdict("required_behavior"),
        extra_behavior=behavior_verdict("extra_behavior"),
    )


def _behavior_equivalence_assessed(checks: BehaviorComparisonChecks) -> bool:
    """Return whether both behavior directions produced comparison results."""

    return all(
        verdict in {"pass", "behavior_mismatch"}
        for verdict in (
            checks.required_behavior,
            checks.extra_behavior,
        )
    )


def _comparison_method(result: dict) -> str:
    """Read the method from private behavior diagnostics."""

    for item in result.get("checks", []):
        if not isinstance(item, dict) or item.get("check") not in {
            "required_behavior",
            "extra_behavior",
        }:
            continue
        diagnostics = item.get("diagnostics")
        if isinstance(diagnostics, dict) and diagnostics.get("method") == (
            "finite_observable_trace_language_inclusion"
        ):
            return "finite_observable_trace_language_inclusion"
    return "shared_complete_state_monitor"


def _image_source_commit(image: str) -> str:
    """Read the exact source revision from one immutable control image."""

    process = subprocess.run(
        [
            "docker",
            "image",
            "inspect",
            image,
            "--format",
            '{{index .Config.Labels "org.opencontainers.image.revision"}}',
        ],
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    revision = process.stdout.strip()
    if process.returncode != 0 or _SOURCE_COMMIT.fullmatch(revision) is None:
        raise ValueError("the evaluator image has no exact source revision")
    return revision


def _write_property_record(
    task_root: Path,
    task: TaskSpec,
    result: dict,
    *,
    evaluator_image: str,
    evaluator_image_source_commit: str,
    evaluator_image_code_sha256: str,
    evaluator_image_rootfs_sha256: str,
    evaluator_image_runtime_sha256: str,
    control_input_task_digest: str,
) -> None:
    """Write strict evidence from one scored-profile control."""

    record = BoundedBehaviorComparisonRecord(
        task_id=task.task_id,
        inputs=behavior_comparison_inputs(task_root, task),
        profile=SCORED_EVALUATOR_PROFILE,
        provenance=current_provenance(
            task_root,
            task,
            repository=ROOT,
            evaluator_image=evaluator_image,
            evaluator_image_source_commit=evaluator_image_source_commit,
            evaluator_image_code_sha256=evaluator_image_code_sha256,
            evaluator_image_rootfs_sha256=evaluator_image_rootfs_sha256,
            evaluator_image_runtime_sha256=evaluator_image_runtime_sha256,
            evaluator_submission_digest=str(result.get("submission_digest")),
            control_input_task_digest=control_input_task_digest,
            evaluator_task_digest=str(result.get("task_digest")),
        ),
        comparison_method=_comparison_method(result),
        checks=_control_checks(result),
    )
    path = task_root / BOUNDED_BEHAVIOR_COMPARISON
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(record.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )


def run(args: argparse.Namespace) -> int:
    expected_profile = (
        args.timeout_seconds,
        args.workers,
        args.max_heap_gb,
    )
    required_profile = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds,
        SCORED_EVALUATOR_PROFILE.workers,
        SCORED_EVALUATOR_PROFILE.java_heap_gb,
    )
    if args.write_property_records and expected_profile != required_profile:
        raise ValueError(
            "property records require the exact scored timeout, workers, and heap"
        )

    toolchain = (
        None
        if args.write_property_records
        else pinned_toolchain(max_heap_gb=args.max_heap_gb)
    )
    evaluator_image: str | None = None
    image_source_commit: str | None = None
    image_code_digest: str | None = None
    image_rootfs_digest: str | None = None
    image_runtime_digest: str | None = None
    if args.write_property_records:
        (
            evaluator_image,
            image_code_digest,
            image_rootfs_digest,
            image_runtime_digest,
        ) = resolve_control_image(args.evaluator_image)
        image_source_commit = _image_source_commit(evaluator_image)
        if image_code_digest != evaluator_code_sha256(ROOT):
            raise ValueError(
                "the evaluator image code digest differs from the checkout"
            )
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
                inherited_modules=source_closure_module_texts(task, task_root),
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
                if args.write_property_records:
                    assert evaluator_image is not None
                    assert image_source_commit is not None
                    assert image_code_digest is not None
                    assert image_rootfs_digest is not None
                    assert image_runtime_digest is not None
                    # A failed refresh must not leave earlier positive evidence.
                    (task_root / BOUNDED_BEHAVIOR_COMPARISON).unlink(
                        missing_ok=True
                    )
                    canonical_task = Path(raw) / "task"
                    candidate = Path(raw) / "submission"
                    candidate.mkdir()
                    canonical_spec = stage_control_task(
                        task_root, canonical_task
                    )
                    canonical_task_digest = directory_digest(canonical_task)
                    write_control_submission(
                        candidate, canonical_task, canonical_spec
                    )
                    result = score_in_docker(
                        canonical_task,
                        candidate,
                        image=evaluator_image,
                        workers=args.workers,
                        behavior_timeout_seconds=args.timeout_seconds,
                    )
                    _write_property_record(
                        task_root,
                        task,
                        result,
                        evaluator_image=evaluator_image,
                        evaluator_image_source_commit=image_source_commit,
                        evaluator_image_code_sha256=image_code_digest,
                        evaluator_image_rootfs_sha256=image_rootfs_digest,
                        evaluator_image_runtime_sha256=image_runtime_digest,
                        control_input_task_digest=canonical_task_digest,
                    )
                    public_checks = _control_checks(result)
                    behavior_pass = public_checks == BehaviorComparisonChecks(
                        package_build="pass",
                        execution="pass",
                        multiple_state="pass",
                        required_behavior="pass",
                        extra_behavior="pass",
                    )
                    equivalence_assessed = _behavior_equivalence_assessed(
                        public_checks
                    )
                    comparison_method = _comparison_method(result)
                else:
                    assert toolchain is not None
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
                        workers=args.workers,
                    )
                    behavior_pass = result["behavior_pass"]
                    equivalence_assessed = result[
                        "behavior_equivalence_assessed"
                    ]
                    public_checks = result["checks"]
                    comparison_method = result["comparison_method"]
            records.append(
                {
                    "task": task_root.name,
                    "task_digest": directory_digest(task_root),
                    "buildable": True,
                    "behavior_pass": behavior_pass,
                    "behavior_equivalence_assessed": equivalence_assessed,
                    "checks": {
                        name: (
                            check["verdict"]
                            if isinstance(check, dict)
                            else check
                        )
                        for name, check in (
                            public_checks.items()
                            if isinstance(public_checks, dict)
                            else public_checks.model_dump(mode="json").items()
                        )
                    },
                    "comparison_method": comparison_method,
                    "error": None,
                }
            )
            print(
                f"{task_root.name}: "
                f"{'pass' if behavior_pass is True else 'not-pass'}",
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
        "workers": args.workers,
        "max_heap_gb": args.max_heap_gb,
        "evaluator_image": evaluator_image,
        "evaluator_image_source_commit": image_source_commit,
        "evaluator_image_rootfs_sha256": image_rootfs_digest,
        "evaluator_image_runtime_sha256": image_runtime_digest,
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
