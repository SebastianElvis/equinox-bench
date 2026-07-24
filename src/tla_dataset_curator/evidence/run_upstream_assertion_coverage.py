#!/usr/bin/env python3
"""Run an unchanged upstream TLC config and record Assert reachability.

The runner discovers assertions from the pinned source.  It does not add a
configuration directive or change any TLA+ source text.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
IMAGE = "tla-agent-bench:semantic-current"
GENERATOR = "src/tla_dataset_curator/evidence/run_upstream_assertion_coverage.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def property_helpers():
    path = ROOT / "scripts" / "build_upstream_property_audit.py"
    spec = importlib.util.spec_from_file_location("property_helpers", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_manifest(task_id: str) -> tuple[Path, dict[str, Any]]:
    package = ROOT / "dataset" / "tasks" / task_id
    value = yaml.safe_load((package / "task.yaml").read_text(encoding="utf-8"))
    if not isinstance(value, dict) or value.get("task_id") != task_id:
        raise ValueError(f"{task_id}: invalid manifest")
    return package, value


def one_local_file(package: Path, manifest: dict[str, Any], role: str) -> tuple[Path, dict[str, Any]]:
    matches = [item for item in manifest.get("local_files", []) if item.get("role") == role]
    if len(matches) != 1:
        raise ValueError(f"expected one {role} file")
    item = matches[0]
    path = package / item["local_path"]
    if sha256(path) != item.get("sha256"):
        raise ValueError(f"hash differs for {path}")
    return path, item


def build(
    task_id: str,
    *,
    image_ref: str = IMAGE,
    image_label: str = IMAGE,
) -> dict[str, Any]:
    package, manifest = load_manifest(task_id)
    root, root_item = one_local_file(package, manifest, "root")
    config, config_item = one_local_file(package, manifest, "config")
    if root.parent != config.parent:
        raise ValueError(f"{task_id}: root and config must share a directory")
    helpers = property_helpers()
    assertions = helpers.find_meaningful_assertions(root.read_bytes())
    if not assertions:
        raise ValueError(f"{task_id}: no meaningful upstream TLC Assert calls")

    inspect = subprocess.run(
        ["docker", "image", "inspect", image_ref, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    image_id = inspect.stdout.strip()
    with tempfile.TemporaryDirectory(prefix=f"tlabench-assert-{task_id}-") as name:
        workspace = Path(name) / "model"
        shutil.copytree(root.parent, workspace)
        command = [
            "docker", "run", "--rm", "--network", "none", "--cpus", "8",
            "--memory", "16g", "-v", f"{workspace}:/model", "-w", "/model",
            "--entrypoint", "java", image_ref, "-Xmx12g", "-cp",
            "/opt/tla/tla2tools.jar", "tlc2.TLC", "-workers", "1", "-coverage",
            "1", "-config", config.name, root.stem,
        ]
        run = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=600,
        )
    output = run.stdout + "\n" + run.stderr
    stats = re.search(
        r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue\.",
        output,
    )
    depth = re.search(r"depth of the complete state graph search is (\d+)\.", output)
    if run.returncode != 0 or stats is None or depth is None:
        raise ValueError(f"{task_id}: unchanged upstream TLC run did not exhaust")
    coverage = []
    for assertion in assertions:
        count = helpers._positive_line_coverage(
            output, module=assertion["module"], line=assertion["line"]
        )
        coverage.append({**assertion, "coverage_count": count})
    if any(item["coverage_count"] is None for item in coverage):
        raise ValueError(f"{task_id}: at least one upstream assertion was not reached")

    smoke = json.loads((package / "source-smoke.json").read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0",
        "artifact_kind": "unchanged_upstream_assertion_coverage",
        "generation": {
            "generator": GENERATOR,
            "source_or_config_modified": False,
            "diagnostic_only": True,
        },
        "task_id": task_id,
        "source": {
            "path": root.relative_to(ROOT).as_posix(),
            "upstream_path": root_item["upstream_path"],
            "sha256": sha256(root),
        },
        "config": {
            "path": config.relative_to(ROOT).as_posix(),
            "upstream_path": config_item["upstream_path"],
            "sha256": sha256(config),
        },
        "execution": {
            "docker_image": image_label,
            "docker_image_id": image_id,
            "network": "none",
            "workers": 1,
            "max_heap_gib": 12,
            "timeout_seconds": 600,
            "toolchain": smoke.get("toolchain"),
            "complete_exhaustive_search": True,
            "states_generated": int(stats.group(1)),
            "distinct_states": int(stats.group(2)),
            "depth": int(depth.group(1)),
        },
        "assertions": coverage,
        "claims": {"official_pass": None, "calibration_acceptance": None},
    }


def render(
    task_id: str,
    *,
    image_ref: str = IMAGE,
    image_label: str = IMAGE,
) -> bytes:
    result = build(task_id, image_ref=image_ref, image_label=image_label)
    return (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    destination = ROOT / "dataset" / "tasks" / args.task_id / "upstream-assertion-coverage.json"
    if args.check:
        if not destination.is_file():
            raise SystemExit(f"missing assertion coverage: {destination.relative_to(ROOT)}")
        previous = json.loads(destination.read_text(encoding="utf-8"))
        execution = previous.get("execution", {})
        content = render(
            args.task_id,
            image_ref=execution.get("docker_image_id", IMAGE),
            image_label=execution.get("docker_image", IMAGE),
        )
        if not destination.is_file() or destination.read_bytes() != content:
            raise SystemExit(f"stale assertion coverage: {destination.relative_to(ROOT)}")
        return 0
    content = render(args.task_id)
    destination.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
