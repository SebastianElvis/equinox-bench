from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from tla_agent_bench.io import directory_digest
from tla_agent_bench.scored_profile import SCORED_EVALUATOR_PROFILE
from tla_dataset_curator import amend_behavior_records as amendment
from tla_dataset_curator.behavior_suitability import BehaviorComparisonChecks


def _prior_receipt_fixture(
    repository: Path,
) -> tuple[Path, Path, tuple[Path, ...], amendment.ControlImageIdentity]:
    snapshot_root = repository / ".context/snapshots"
    snapshot_root.mkdir(parents=True)
    image = amendment.ControlImageIdentity(
        reference="control@sha256:" + "a" * 64,
        source_commit=amendment.SOURCE_COMMIT,
        code_sha256="b" * 64,
        rootfs_sha256="c" * 64,
        runtime_sha256="d" * 64,
    )
    tasks = []
    for task in amendment.TASKS:
        snapshot = snapshot_root / f"{task}.README.md"
        snapshot.write_text(task, encoding="utf-8")
        tasks.append(
            {
                "task_id": task,
                "record_path": (
                    f"dataset/tasks/{task}/analysis/"
                    "bounded-behavior-comparison.yaml"
                ),
                "record_before_sha256": "e" * 64,
                "record_after_sha256": "f" * 64,
                "control_input_task_digest": "sha256:" + "1" * 64,
                "canonical_control_task_digest": "sha256:" + "2" * 64,
                "readme_snapshot": {
                    "path": snapshot.name,
                    "sha256": amendment.sha256_file(snapshot),
                    "applied": task in amendment.SNAPSHOT_TASKS,
                },
            }
        )
    calibration_paths = (
        repository / ".context/calibration-one.json",
        repository / ".context/calibration-two.json",
    )
    for index, path in enumerate(calibration_paths):
        path.write_text(f"{{\"index\": {index}}}\n", encoding="utf-8")
    receipt = {
        "schema_version": "1.0",
        "kind": "bounded_behavior_control_record_amendment",
        "source_commit": amendment.SOURCE_COMMIT,
        "evaluator_image": {
            "reference": image.reference,
            "source_commit": image.source_commit,
            "code_sha256": image.code_sha256,
            "rootfs_sha256": image.rootfs_sha256,
            "runtime_sha256": image.runtime_sha256,
        },
        "calibration_records": [
            {
                "path": path.relative_to(repository).as_posix(),
                "sha256": amendment.sha256_file(path),
            }
            for path in calibration_paths
        ],
        "snapshot_root": snapshot_root.relative_to(repository).as_posix(),
        "tasks": tasks,
    }
    receipt_path = repository / ".context/prior-amendment.json"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    return receipt_path, snapshot_root, calibration_paths, image


def _commit(repository: Path) -> str:
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
    environment = dict(os.environ)
    environment.update(
        {
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "-m",
            "fixture",
        ],
        check=True,
        capture_output=True,
        env=environment,
    )
    return subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def test_command_requires_the_prior_amendment_receipt() -> None:
    parser = argparse.ArgumentParser()
    amendment.add_arguments(parser)
    arguments = [
        "--snapshot-root",
        "snapshots",
        "--calibration-record",
        "calibration.json",
        "--evaluator-image",
        "control@sha256:" + "a" * 64,
        "--output",
        "receipt.json",
    ]

    with pytest.raises(SystemExit):
        parser.parse_args(arguments)

    parsed = parser.parse_args(
        [
            *arguments,
            "--prior-amendment-receipt",
            "prior-receipt.json",
        ]
    )
    assert parsed.prior_amendment_receipt == Path("prior-receipt.json")


def test_prior_amendment_receipt_rejects_tampered_calibration_hash(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "repository"
    receipt, snapshot_root, calibration_paths, image = _prior_receipt_fixture(
        repository
    )
    tasks = amendment._prior_amendment_tasks(
        receipt,
        repository,
        snapshot_root,
        calibration_paths,
        image,
    )
    assert set(tasks) == set(amendment.TASKS)

    payload = json.loads(receipt.read_text(encoding="utf-8"))
    payload["calibration_records"][0]["sha256"] = "0" * 64
    receipt.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="calibration records differ"):
        amendment._prior_amendment_tasks(
            receipt,
            repository,
            snapshot_root,
            calibration_paths,
            image,
        )


def test_reconstruction_uses_only_the_named_readme_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = tmp_path / "repository"
    task = repository / "dataset/tasks/task-a"
    (task / "analysis").mkdir(parents=True)
    (task / "README.md").write_text("commit README\n", encoding="utf-8")
    (task / "input.txt").write_text("input\n", encoding="utf-8")
    (task / "analysis/bounded-behavior-comparison.yaml").write_text(
        "old evidence\n", encoding="utf-8"
    )
    subprocess.run(["git", "-C", str(repository), "init", "-q"], check=True)
    commit = _commit(repository)
    monkeypatch.setattr(amendment, "SOURCE_COMMIT", commit)
    snapshot = tmp_path / "task-a.README.md"
    snapshot.write_text("evaluated README\n", encoding="utf-8")

    reconstructed, temporary = amendment._reconstruct_control_input(
        repository, "task-a", snapshot
    )
    try:
        first = directory_digest(reconstructed)
        assert (reconstructed / "README.md").read_text() == "evaluated README\n"
        assert not (
            reconstructed / "analysis/bounded-behavior-comparison.yaml"
        ).exists()
    finally:
        temporary.cleanup()

    snapshot.write_text("tampered README\n", encoding="utf-8")
    reconstructed, temporary = amendment._reconstruct_control_input(
        repository, "task-a", snapshot
    )
    try:
        assert directory_digest(reconstructed) != first
    finally:
        temporary.cleanup()


def test_snapshot_inventory_rejects_one_extra_file(tmp_path: Path) -> None:
    for task in amendment.TASKS:
        (tmp_path / f"{task}.README.md").write_text(task, encoding="utf-8")
    assert set(amendment._snapshot_inventory(tmp_path)) == set(amendment.TASKS)

    (tmp_path / "extra.README.md").write_text("extra", encoding="utf-8")
    with pytest.raises(ValueError, match="snapshot set differs"):
        amendment._snapshot_inventory(tmp_path)


def test_amendment_rejects_changed_calibration_checks() -> None:
    checks = BehaviorComparisonChecks(
        package_build="pass",
        execution="pass",
        multiple_state="pass",
        required_behavior="pass",
        extra_behavior="pass",
    )
    record = SimpleNamespace(
        checks=checks,
        comparison_method="shared_complete_state_monitor",
    )
    calibration = {
        "task_digest": "sha256:" + "a" * 64,
        "buildable": True,
        "behavior_pass": True,
        "behavior_equivalence_assessed": True,
        "checks": checks.model_dump(mode="json"),
        "comparison_method": "shared_complete_state_monitor",
        "error": None,
    }
    amendment._validate_calibration_task(calibration, record)

    calibration["checks"]["extra_behavior"] = "resource_limit"
    with pytest.raises(ValueError, match="checks differ"):
        amendment._validate_calibration_task(calibration, record)


def test_calibration_header_rejects_a_different_image(tmp_path: Path) -> None:
    image = amendment.ControlImageIdentity(
        reference="control@sha256:" + "a" * 64,
        source_commit=amendment.SOURCE_COMMIT,
        code_sha256="b" * 64,
        rootfs_sha256="c" * 64,
        runtime_sha256="d" * 64,
    )
    records = []
    for task in amendment.TASKS:
        records.append(
            {
                "task": task,
                "task_digest": "sha256:" + "e" * 64,
                "buildable": True,
                "behavior_pass": True,
                "behavior_equivalence_assessed": True,
                "checks": {},
                "comparison_method": "shared_complete_state_monitor",
                "error": None,
            }
        )
    payload = {
        "schema_version": "1.0",
        "kind": "source_derived_reference_candidate_calibration",
        "timeout_seconds_per_direction": (
            SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
        ),
        "workers": SCORED_EVALUATOR_PROFILE.workers,
        "max_heap_gb": SCORED_EVALUATOR_PROFILE.java_heap_gb,
        "evaluator_image": "control@sha256:" + "f" * 64,
        "evaluator_image_rootfs_sha256": image.rootfs_sha256,
        "evaluator_image_runtime_sha256": image.runtime_sha256,
        "records": records,
    }
    path = tmp_path / "calibration.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="different evaluator_image"):
        amendment._calibration_records((path,), image)
