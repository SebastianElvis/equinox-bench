"""Amend the six final control records without running TLC again."""

from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from tla_agent_bench.evaluator import resolve_control_image
from tla_agent_bench.io import directory_digest, load_model, sha256_file
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    evaluator_code_sha256,
)
from tla_agent_bench.task_package import (
    BOUNDED_BEHAVIOR_COMPARISON,
    TASK_MANIFEST,
)

from .behavior_suitability import (
    BoundedBehaviorComparisonRecord,
    control_task_digest,
    control_writer_code_sha256,
    record_is_current,
)
from .calibrate_reference_candidates import _image_source_commit


ROOT = Path(__file__).resolve().parents[2]
SOURCE_COMMIT = "b6ad7e8c2731311600ab82ebcadc5a61ddb36dfb"
TASKS = (
    "asynchronous-termination-abstraction",
    "bosco-one-step-core",
    "disruptor-mpmc",
    "disruptor-spmc",
    "linux-qspinlock",
    "unodb-olc-upsert-erase",
)
SNAPSHOT_TASKS = frozenset(
    {
        "asynchronous-termination-abstraction",
        "bosco-one-step-core",
        "linux-qspinlock",
        "unodb-olc-upsert-erase",
    }
)
CALIBRATION_KEYS = {
    "schema_version",
    "kind",
    "timeout_seconds_per_direction",
    "workers",
    "max_heap_gb",
    "evaluator_image",
    "evaluator_image_rootfs_sha256",
    "evaluator_image_runtime_sha256",
    "records",
}
CALIBRATION_RECORD_KEYS = {
    "task",
    "task_digest",
    "buildable",
    "behavior_pass",
    "behavior_equivalence_assessed",
    "checks",
    "comparison_method",
    "error",
}
PRIOR_RECEIPT_KEYS = {
    "schema_version",
    "kind",
    "source_commit",
    "evaluator_image",
    "calibration_records",
    "snapshot_root",
    "tasks",
}
PRIOR_TASK_KEYS = {
    "task_id",
    "record_path",
    "record_before_sha256",
    "record_after_sha256",
    "control_input_task_digest",
    "canonical_control_task_digest",
    "readme_snapshot",
}
PRIOR_SNAPSHOT_KEYS = {"path", "sha256", "applied"}


@dataclass(frozen=True)
class ControlImageIdentity:
    reference: str
    source_commit: str
    code_sha256: str
    rootfs_sha256: str
    runtime_sha256: str


@dataclass(frozen=True)
class Amendment:
    path: Path
    before: bytes
    after: bytes


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--snapshot-root", type=Path, required=True)
    parser.add_argument(
        "--calibration-record", type=Path, action="append", required=True
    )
    parser.add_argument("--prior-amendment-receipt", type=Path, required=True)
    parser.add_argument("--evaluator-image", required=True)
    parser.add_argument("--output", type=Path, required=True)


def _read_object(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON file: {path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"expected one JSON object: {path}")
    return payload


def _digest_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _relative_control_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError(f"the control path leaves the repository: {path}") from exc


def _require_commit(repository: Path, commit: str) -> None:
    if commit != SOURCE_COMMIT:
        raise ValueError(f"the amendment requires source commit {SOURCE_COMMIT}")
    process = subprocess.run(
        ["git", "-C", str(repository), "cat-file", "-e", f"{commit}^{{commit}}"],
        capture_output=True,
        check=False,
    )
    if process.returncode != 0:
        raise ValueError(f"the source commit is missing: {commit}")


def _archive_paths(
    repository: Path,
    commit: str,
    paths: tuple[str, ...],
    destination: Path,
) -> None:
    process = subprocess.run(
        ["git", "-C", str(repository), "archive", "--format=tar", commit, *paths],
        capture_output=True,
        check=False,
    )
    if process.returncode != 0:
        raise ValueError("cannot read the source tree for the amendment")
    with tarfile.open(fileobj=io.BytesIO(process.stdout), mode="r:") as archive:
        for member in archive.getmembers():
            relative = PurePosixPath(member.name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("the source archive contains an unsafe path")
            target = destination.joinpath(*relative.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile():
                raise ValueError("the source archive contains a non-regular file")
            source = archive.extractfile(member)
            if source is None:
                raise ValueError("the source archive file is unavailable")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read())


def _snapshot_inventory(snapshot_root: Path) -> dict[str, Path]:
    if not snapshot_root.is_dir() or snapshot_root.is_symlink():
        raise ValueError("the README snapshot root is invalid")
    expected = {f"{task}.README.md" for task in TASKS}
    actual: set[str] = set()
    result: dict[str, Path] = {}
    for path in snapshot_root.rglob("*"):
        if path.is_dir() and not path.is_symlink():
            continue
        if not path.is_file() or path.is_symlink():
            raise ValueError("a README snapshot is not a regular file")
        relative = path.relative_to(snapshot_root).as_posix()
        actual.add(relative)
        if relative.endswith(".README.md"):
            result[relative.removesuffix(".README.md")] = path
    if actual != expected:
        raise ValueError("the README snapshot set differs from the four-task set")
    return result


def _reconstruct_control_input(
    repository: Path,
    task_id: str,
    snapshot: Path | None,
) -> tuple[Path, tempfile.TemporaryDirectory[str]]:
    temporary = tempfile.TemporaryDirectory(prefix="tlabench-control-amend-")
    root = Path(temporary.name)
    relative = f"dataset/tasks/{task_id}"
    try:
        _archive_paths(repository, SOURCE_COMMIT, (relative,), root)
        task_root = root / relative
        (task_root / BOUNDED_BEHAVIOR_COMPARISON).unlink(missing_ok=True)
        if snapshot is not None:
            (task_root / "README.md").write_bytes(snapshot.read_bytes())
        return task_root, temporary
    except Exception:
        temporary.cleanup()
        raise


def _source_evaluator_digest(repository: Path) -> str:
    with tempfile.TemporaryDirectory(prefix="tlabench-evaluator-source-") as raw:
        root = Path(raw)
        _archive_paths(
            repository,
            SOURCE_COMMIT,
            (
                "src/tla",
                "src/tla_agent_bench",
                "docker",
                "java/SanySemantics.java",
                "pyproject.toml",
                "scripts/build-evaluator-image",
                "uv.lock",
            ),
            root,
        )
        return evaluator_code_sha256(root)


def _resolve_image(image: str) -> ControlImageIdentity:
    reference, code, rootfs, runtime = resolve_control_image(image)
    return ControlImageIdentity(
        reference=reference,
        source_commit=_image_source_commit(reference),
        code_sha256=code,
        rootfs_sha256=rootfs,
        runtime_sha256=runtime,
    )


def _calibration_records(
    paths: tuple[Path, ...],
    image: ControlImageIdentity,
) -> dict[str, dict[str, Any]]:
    expected_header = {
        "schema_version": "1.0",
        "kind": "source_derived_reference_candidate_calibration",
        "timeout_seconds_per_direction": (
            SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
        ),
        "workers": SCORED_EVALUATOR_PROFILE.workers,
        "max_heap_gb": SCORED_EVALUATOR_PROFILE.java_heap_gb,
        "evaluator_image": image.reference,
        "evaluator_image_rootfs_sha256": image.rootfs_sha256,
        "evaluator_image_runtime_sha256": image.runtime_sha256,
    }
    by_task: dict[str, dict[str, Any]] = {}
    for path in paths:
        payload = _read_object(path)
        if set(payload) != CALIBRATION_KEYS:
            raise ValueError("the calibration record fields differ")
        for name, expected in expected_header.items():
            if payload.get(name) != expected:
                raise ValueError(
                    f"the calibration record has a different {name}"
                )
        records = payload.get("records")
        if not isinstance(records, list) or not records:
            raise ValueError("a calibration record contains no task")
        for item in records:
            if not isinstance(item, dict) or set(item) != CALIBRATION_RECORD_KEYS:
                raise ValueError("a calibration task record has different fields")
            task_id = item.get("task")
            if not isinstance(task_id, str) or task_id in by_task:
                raise ValueError("a calibration task identity is invalid")
            by_task[task_id] = item
    if tuple(sorted(by_task)) != tuple(sorted(TASKS)):
        raise ValueError("the calibration task set differs")
    return by_task


def _validate_calibration_task(
    calibration: dict[str, Any],
    record: BoundedBehaviorComparisonRecord,
) -> None:
    checks = record.checks.model_dump(mode="json")
    behavior = (record.checks.required_behavior, record.checks.extra_behavior)
    expected_pass = all(value == "pass" for value in checks.values())
    expected_assessed = all(
        value in {"pass", "behavior_mismatch"} for value in behavior
    )
    if calibration.get("buildable") is not True or calibration.get("error") is not None:
        raise ValueError("the calibration task did not complete")
    if calibration.get("checks") != checks:
        raise ValueError("the calibration checks differ from the strict record")
    if calibration.get("behavior_pass") is not expected_pass:
        raise ValueError("the calibration pass result differs")
    if calibration.get("behavior_equivalence_assessed") is not expected_assessed:
        raise ValueError("the calibration assessment result differs")
    if calibration.get("comparison_method") != record.comparison_method:
        raise ValueError("the calibration comparison method differs")
    task_digest = calibration.get("task_digest")
    if not isinstance(task_digest, str) or not task_digest.startswith("sha256:"):
        raise ValueError("the calibration task digest is invalid")


def _prior_amendment_tasks(
    path: Path,
    repository: Path,
    snapshot_root: Path,
    calibration_paths: tuple[Path, ...],
    image: ControlImageIdentity,
) -> dict[str, dict[str, Any]]:
    receipt = _read_object(path)
    if set(receipt) != PRIOR_RECEIPT_KEYS:
        raise ValueError("the prior amendment receipt fields differ")
    if (
        receipt.get("schema_version") != "1.0"
        or receipt.get("kind") != "bounded_behavior_control_record_amendment"
        or receipt.get("source_commit") != SOURCE_COMMIT
    ):
        raise ValueError("the prior amendment receipt identity differs")
    expected_image = {
        "reference": image.reference,
        "source_commit": image.source_commit,
        "code_sha256": image.code_sha256,
        "rootfs_sha256": image.rootfs_sha256,
        "runtime_sha256": image.runtime_sha256,
    }
    if receipt.get("evaluator_image") != expected_image:
        raise ValueError("the prior amendment image identity differs")
    if receipt.get("snapshot_root") != _relative_control_path(
        snapshot_root, repository
    ):
        raise ValueError("the prior amendment snapshot root differs")
    expected_calibrations = [
        {
            "path": _relative_control_path(item, repository),
            "sha256": sha256_file(item),
        }
        for item in calibration_paths
    ]
    if receipt.get("calibration_records") != expected_calibrations:
        raise ValueError("the prior amendment calibration records differ")
    tasks = receipt.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != len(TASKS):
        raise ValueError("the prior amendment task set differs")
    by_task: dict[str, dict[str, Any]] = {}
    for item in tasks:
        if not isinstance(item, dict) or set(item) != PRIOR_TASK_KEYS:
            raise ValueError("a prior amendment task record is invalid")
        snapshot = item.get("readme_snapshot")
        if not isinstance(snapshot, dict) or set(snapshot) != PRIOR_SNAPSHOT_KEYS:
            raise ValueError("a prior amendment README snapshot is invalid")
        task_id = item.get("task_id")
        if not isinstance(task_id, str) or task_id in by_task:
            raise ValueError("a prior amendment task identity is invalid")
        by_task[task_id] = item
    if tuple(sorted(by_task)) != tuple(sorted(TASKS)):
        raise ValueError("the prior amendment task identities differ")
    return by_task


def build_amendments(
    repository: Path,
    snapshot_root: Path,
    calibration_paths: tuple[Path, ...],
    prior_amendment_path: Path,
    image: ControlImageIdentity,
) -> tuple[list[Amendment], dict[str, Any]]:
    repository = repository.resolve()
    _require_commit(repository, image.source_commit)
    if image.code_sha256 != _source_evaluator_digest(repository):
        raise ValueError("the image code differs from its source commit")
    if image.code_sha256 != evaluator_code_sha256(repository):
        raise ValueError("the current evaluator code differs from the final image")
    snapshots = _snapshot_inventory(snapshot_root.resolve())
    calibration_paths = tuple(path.resolve() for path in calibration_paths)
    calibration = _calibration_records(calibration_paths, image)
    prior_amendment_path = prior_amendment_path.resolve()
    prior_tasks = _prior_amendment_tasks(
        prior_amendment_path,
        repository,
        snapshot_root,
        calibration_paths,
        image,
    )
    amendments: list[Amendment] = []
    receipt_tasks: list[dict[str, Any]] = []
    for task_id in TASKS:
        package = repository / "dataset/tasks" / task_id
        record_path = package / BOUNDED_BEHAVIOR_COMPARISON
        before = record_path.read_bytes()
        raw = yaml.safe_load(before)
        if not isinstance(raw, dict) or raw.get("schema_version") != "2.0":
            raise ValueError(f"the {task_id} record is not an amendable v2 record")
        provenance = raw.get("provenance")
        if not isinstance(provenance, dict):
            raise ValueError(f"the {task_id} record has no provenance")
        if provenance.get("evaluator_image_source_commit") != SOURCE_COMMIT:
            raise ValueError(f"the {task_id} source amendment differs")
        old_control_digest = provenance.get("control_input_task_digest")
        if old_control_digest != provenance.get("evaluator_task_digest"):
            raise ValueError(f"the {task_id} raw task digests differ")
        prior = prior_tasks[task_id]
        if prior.get("record_after_sha256") != _digest_bytes(before):
            raise ValueError(f"the {task_id} prior amended record differs")
        if prior.get("control_input_task_digest") != old_control_digest:
            raise ValueError(f"the {task_id} prior input digest differs")
        if prior.get("canonical_control_task_digest") != provenance.get(
            "control_task_digest"
        ):
            raise ValueError(f"the {task_id} prior canonical digest differs")
        amended_raw = copy.deepcopy(raw)
        amended_raw["schema_version"] = "3.0"
        amended_provenance = amended_raw["provenance"]
        legacy = BoundedBehaviorComparisonRecord.model_validate(amended_raw)
        _validate_calibration_task(calibration[task_id], legacy)
        if legacy.profile != SCORED_EVALUATOR_PROFILE:
            raise ValueError(f"the {task_id} scored profile differs")
        if (
            legacy.provenance.evaluator_image != image.reference
            or legacy.provenance.evaluator_image_code_sha256 != image.code_sha256
            or legacy.provenance.evaluator_image_rootfs_sha256 != image.rootfs_sha256
            or legacy.provenance.evaluator_image_runtime_sha256
            != image.runtime_sha256
        ):
            raise ValueError(f"the {task_id} evaluator image differs")

        snapshot_record = snapshots[task_id]
        expected_snapshot = {
            "path": _relative_control_path(snapshot_record, snapshot_root),
            "sha256": sha256_file(snapshot_record),
            "applied": task_id in SNAPSHOT_TASKS,
        }
        if prior.get("readme_snapshot") != expected_snapshot:
            raise ValueError(f"the {task_id} prior README snapshot differs")
        expected_record_path = _relative_control_path(record_path, repository)
        if prior.get("record_path") != expected_record_path:
            raise ValueError(f"the {task_id} prior record path differs")
        snapshot = snapshot_record if task_id in SNAPSHOT_TASKS else None
        reconstructed, temporary = _reconstruct_control_input(
            repository, task_id, snapshot
        )
        try:
            reconstructed_digest = directory_digest(reconstructed)
        finally:
            temporary.cleanup()
        if reconstructed_digest != old_control_digest:
            raise ValueError(f"the {task_id} reconstructed task digest differs")

        task = load_model(package / TASK_MANIFEST, TaskSpec)
        canonical_digest = control_task_digest(package)
        if canonical_digest != provenance.get("control_task_digest"):
            raise ValueError(f"the {task_id} v2 canonical digest differs")
        amended_provenance["control_task_digest"] = canonical_digest
        amended_provenance["control_writer_sha256"] = (
            control_writer_code_sha256(repository)
        )
        amended = BoundedBehaviorComparisonRecord.model_validate(amended_raw)
        if not record_is_current(amended, package, task, repository=repository):
            raise ValueError(f"the amended {task_id} record is not current")
        after = yaml.safe_dump(
            amended.model_dump(mode="json"), sort_keys=False
        ).encode("utf-8")
        snapshot_entry = expected_snapshot
        amendments.append(Amendment(record_path, before, after))
        receipt_tasks.append(
            {
                "task_id": task_id,
                "record_path": _relative_control_path(record_path, repository),
                "record_before_sha256": _digest_bytes(before),
                "record_after_sha256": _digest_bytes(after),
                "control_input_task_digest": reconstructed_digest,
                "canonical_control_task_digest": canonical_digest,
                "readme_snapshot": snapshot_entry,
            }
        )
    receipt = {
        "schema_version": "1.0",
        "kind": "bounded_behavior_control_record_amendment",
        "source_commit": SOURCE_COMMIT,
        "evaluator_image": {
            "reference": image.reference,
            "source_commit": image.source_commit,
            "code_sha256": image.code_sha256,
            "rootfs_sha256": image.rootfs_sha256,
            "runtime_sha256": image.runtime_sha256,
        },
        "calibration_records": [
            {
                "path": _relative_control_path(path, repository),
                "sha256": sha256_file(path),
            }
            for path in calibration_paths
        ],
        "prior_amendment_receipt": {
            "path": _relative_control_path(prior_amendment_path, repository),
            "sha256": sha256_file(prior_amendment_path),
        },
        "snapshot_root": _relative_control_path(snapshot_root, repository),
        "tasks": receipt_tasks,
    }
    return amendments, receipt


def _write_atomic(path: Path, content: bytes) -> None:
    temporary = path.with_name(f".{path.name}.amend.tmp")
    try:
        temporary.write_bytes(content)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def run(args: argparse.Namespace) -> int:
    output = args.output.resolve()
    if output.exists():
        raise ValueError(f"the amendment receipt exists: {output}")
    image = _resolve_image(args.evaluator_image)
    amendments, receipt = build_amendments(
        ROOT,
        args.snapshot_root.resolve(),
        tuple(path.resolve() for path in args.calibration_record),
        args.prior_amendment_receipt.resolve(),
        image,
    )
    written: list[Amendment] = []
    try:
        for amendment in amendments:
            _write_atomic(amendment.path, amendment.after)
            written.append(amendment)
        _write_atomic(
            output,
            (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8"),
        )
    except Exception:
        for amendment in written:
            _write_atomic(amendment.path, amendment.before)
        raise
    print(f"amended {len(amendments)} bounded behavior records")
    return 0
