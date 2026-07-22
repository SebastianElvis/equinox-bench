#!/usr/bin/env python3
"""Copy one committed exact probe into an existing task package."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def committed(path: Path) -> bytes:
    relative = path.relative_to(ROOT).as_posix()
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    if path.is_symlink() or not path.is_file() or path.read_bytes() != result.stdout:
        raise ValueError(f"committed input has worktree drift: {relative}")
    return result.stdout


def safe_registry_report(raw: str) -> Path:
    relative = PurePosixPath(raw)
    if (
        relative.is_absolute()
        or ".." in relative.parts
        or relative.as_posix() != raw
        or relative.parent.as_posix() != "registry"
        or relative.suffix != ".json"
    ):
        raise ValueError("report must be one normalized registry JSON path")
    return ROOT.joinpath(*relative.parts)


def mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a mapping")
    return value


def validate(report_path: Path, task_id: str) -> bytes:
    content = committed(report_path)
    report = mapping(json.loads(content), "report")
    tasks = report.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact report must contain one task")
    task = mapping(tasks[0], "task")
    directions = task.get("directions")
    expected_directions = {
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    }
    if (
        task.get("task_id") != task_id
        or task.get("classification") != "pass"
        or task.get("semantic_pass") is not True
        or task.get("semantic_equivalence_assessed") is not True
        or task.get("official_pass", "missing") is not None
        or not isinstance(directions, dict)
        or set(directions) != expected_directions
        or any(
            value.get("verdict") != "pass"
            or not isinstance(value.get("distinct_states"), int)
            or value["distinct_states"] < 1
            for value in directions.values()
        )
    ):
        raise ValueError("report is not an exhaustive diagnostic identity pass")
    execution = mapping(report.get("execution"), "execution")
    if execution.get("audited_exact_config_semantics") is not True:
        raise ValueError("report did not preserve exact configured semantics")
    package_value = task.get("package_path")
    expected_package = f"breadth-tasks/{task_id}"
    if package_value != expected_package:
        raise ValueError("report package path differs")
    package = ROOT / expected_package
    manifest = package / "breadth-task.yaml"
    contract = package / "semantic-contract.yaml"
    config = package / "semantic-small.cfg"
    for path in (manifest, contract, config):
        committed(path)
    if task.get("manifest_path") != manifest.relative_to(ROOT).as_posix():
        raise ValueError("report manifest path differs")
    source = ROOT / str(task.get("source_path"))
    source_content = committed(source)
    if sha256(source_content) != task.get("source_sha256"):
        raise ValueError("report source hash differs")
    exact_config = package / str(task.get("config_local_path"))
    exact_config_content = committed(exact_config)
    if sha256(exact_config_content) != task.get("config_sha256"):
        raise ValueError("report exact config hash differs")
    if report.get("diagnostic_only") is not True or report.get(
        "official_pass", "missing"
    ) is not None:
        raise ValueError("report header claims a score")
    return content


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = safe_registry_report(args.report)
    content = validate(report, args.task_id)
    destination = ROOT / "breadth-tasks" / args.task_id / "exact-source-identity.json"
    if args.check:
        if not destination.is_file() or destination.read_bytes() != content:
            raise SystemExit(
                f"stale exact identity: {destination.relative_to(ROOT)}"
            )
        return 0
    if destination.exists():
        raise FileExistsError(f"refusing to replace existing identity: {destination}")
    destination.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
