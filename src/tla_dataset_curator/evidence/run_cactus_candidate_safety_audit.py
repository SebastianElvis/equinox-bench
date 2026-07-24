#!/usr/bin/env python3
"""Exhaustively check the exact Cactus candidate's pinned source assertions.

This audit changes only the upstream module header from ``double_buffer`` to
``Solution``. It uses the byte-identical upstream TLC configuration and the
Docker image pinned by the upstream assertion audit. No safety predicate,
transition, constant, or finite scope is added here.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.task_eval import (  # noqa: E402
    TLAPLUS_TOOLS_SHA256,
    TLAPLUS_TOOLS_VERSION,
)
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402


TASK_ID = "cactus-double-buffer"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/tla/double_buffer/original/double_buffer.tla"
CONFIG = PACKAGE / "upstream/tla/double_buffer/original/double_buffer.cfg"
IDENTITY = PACKAGE / "exact-source-identity.json"
UPSTREAM_AUDIT = PACKAGE / "upstream-assertion-coverage.json"
DESTINATION = PACKAGE / "candidate-safety-audit.json"
GENERATOR = "src/tla_dataset_curator/evidence/run_cactus_candidate_safety_audit.py"
STATS_RE = re.compile(
    r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue\."
)
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)\.")
HEADER_RE = re.compile(rb"(?m)^-+ MODULE double_buffer -+$")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path.relative_to(ROOT)}")
    return value


def property_helpers():
    path = ROOT / "scripts" / "build_upstream_property_audit.py"
    spec = importlib.util.spec_from_file_location("property_helpers", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact_candidate() -> bytes:
    source = SOURCE.read_bytes()
    matches = list(HEADER_RE.finditer(source))
    if len(matches) != 1:
        raise ValueError("pinned source must have one double_buffer module header")
    match = matches[0]
    renamed_header = re.sub(rb"double_buffer", b"Solution", match.group(0), count=1)
    candidate = source[: match.start()] + renamed_header + source[match.end() :]

    identity = load_json(IDENTITY)
    tasks = identity.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact-source identity must contain exactly one task")
    task = tasks[0]
    rename = task.get("header_rename", {})
    if task.get("task_id") != TASK_ID:
        raise ValueError("exact-source identity task differs")
    if task.get("classification") != "pass" or task.get("semantic_pass") is not True:
        raise ValueError("exact-source identity has not passed")
    if task.get("source_sha256") != sha256(SOURCE):
        raise ValueError("exact-source identity source digest differs")
    if task.get("config_sha256") != sha256(CONFIG):
        raise ValueError("exact-source identity config digest differs")
    if rename.get("source_sha256") != sha256(SOURCE):
        raise ValueError("header-rename source digest differs")
    if rename.get("candidate_sha256") != sha256_bytes(candidate):
        raise ValueError("header-only candidate digest differs")
    if rename.get("reversible_header_only") is not True:
        raise ValueError("header rename is not attested as reversible")
    return candidate


def pinned_image(upstream: dict[str, Any]) -> tuple[str, str]:
    execution = upstream.get("execution", {})
    image_id = execution.get("docker_image_id")
    image_label = execution.get("docker_image")
    if not isinstance(image_id, str) or not image_id.startswith("sha256:"):
        raise ValueError("upstream assertion audit has no pinned Docker image ID")
    if not isinstance(image_label, str) or not image_label:
        raise ValueError("upstream assertion audit has no Docker image label")
    inspected = subprocess.run(
        ["docker", "image", "inspect", image_id, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if inspected != image_id:
        raise ValueError("Docker resolved a different image ID")
    jar = subprocess.run(
        [
            "docker", "run", "--rm", "--network", "none", "--entrypoint",
            "sha256sum", image_id, "/opt/tla/tla2tools.jar",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("pinned image contains a different TLA+ Tools JAR")
    toolchain = execution.get("toolchain", {})
    if toolchain != {
        "pinned": True,
        "sha256": TLAPLUS_TOOLS_SHA256,
        "version": TLAPLUS_TOOLS_VERSION,
    }:
        raise ValueError("upstream assertion audit toolchain differs")
    return image_id, image_label


def build() -> dict[str, Any]:
    candidate = exact_candidate()
    upstream = load_json(UPSTREAM_AUDIT)
    if upstream.get("task_id") != TASK_ID:
        raise ValueError("upstream assertion audit task differs")
    if upstream.get("source", {}).get("sha256") != sha256(SOURCE):
        raise ValueError("upstream assertion audit source digest differs")
    if upstream.get("config", {}).get("sha256") != sha256(CONFIG):
        raise ValueError("upstream assertion audit config digest differs")
    if upstream.get("execution", {}).get("complete_exhaustive_search") is not True:
        raise ValueError("upstream assertion audit is not exhaustive")
    image_id, image_label = pinned_image(upstream)

    helpers = property_helpers()
    source_assertions = helpers.find_meaningful_assertions(SOURCE.read_bytes())
    candidate_assertions = helpers.find_meaningful_assertions(candidate)
    if len(source_assertions) == 0 or len(candidate_assertions) != len(source_assertions):
        raise ValueError("candidate does not preserve every source assertion")
    for source_item, candidate_item in zip(source_assertions, candidate_assertions, strict=True):
        if candidate_item != {**source_item, "module": "Solution"}:
            raise ValueError("candidate assertion differs beyond the module name")

    with tempfile.TemporaryDirectory(prefix="tlabench-cactus-candidate-safety-") as raw:
        work = Path(raw) / "model"
        shutil.copytree(SOURCE.parent, work)
        (work / SOURCE.name).unlink()
        (work / "Solution.tla").write_bytes(candidate)
        # The filename is local evaluator plumbing. Its bytes are the exact
        # upstream config, including Spec and the two finite constants.
        (work / "Solution.cfg").write_bytes(CONFIG.read_bytes())
        command = [
            "docker", "run", "--rm", "--network", "none", "--cpus", "8",
            "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
            "--entrypoint", "java", image_id, "-Xmx12g", "-cp",
            "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
            "-coverage", "1", "-config", "Solution.cfg", "Solution",
        ]
        with exclusive_host_probe_lock():
            run = subprocess.run(
                command,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=600,
            )
    output = run.stdout + "\n" + run.stderr
    stats = STATS_RE.search(output)
    depth = DEPTH_RE.search(output)
    if run.returncode != 0 or stats is None or depth is None:
        raise ValueError("exact candidate did not complete exhaustive TLC checking")
    if "Error: The behavior up to this point is:" in output or "Failure of assertion" in output:
        raise ValueError("exact candidate violated a pinned upstream assertion")

    candidate_coverage = []
    for assertion in candidate_assertions:
        count = helpers._positive_line_coverage(
            output, module="Solution", line=assertion["line"]
        )
        if count is None:
            raise ValueError(
                f"exact candidate did not exercise assertion at line {assertion['line']}"
            )
        candidate_coverage.append({**assertion, "coverage_count": count})

    upstream_coverage = upstream.get("assertions")
    expected_coverage = [
        {**item, "module": "Solution"} for item in upstream_coverage
    ] if isinstance(upstream_coverage, list) else None
    if candidate_coverage != expected_coverage:
        raise ValueError("candidate assertion coverage differs from pinned upstream coverage")
    upstream_execution = upstream["execution"]
    observed_graph = {
        "states_generated": int(stats.group(1)),
        "distinct_states": int(stats.group(2)),
        "depth": int(depth.group(1)),
    }
    expected_graph = {
        key: upstream_execution[key]
        for key in ("states_generated", "distinct_states", "depth")
    }
    if observed_graph != expected_graph:
        raise ValueError("candidate state graph differs from the pinned upstream graph")

    return {
        "schema_version": "1.0",
        "artifact_kind": "exact_identity_candidate_upstream_assertion_safety_audit",
        "task_id": TASK_ID,
        "generation": {
            "generator": GENERATOR,
            "protocol_semantics_added": False,
            "safety_predicates_added": False,
            "constants_or_scope_added": False,
            "config_bytes_modified": False,
            "candidate_change": "module_header_double_buffer_to_Solution_only",
        },
        "inputs": {
            "source": {"path": SOURCE.relative_to(ROOT).as_posix(), "sha256": sha256(SOURCE)},
            "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": sha256(CONFIG)},
            "exact_source_identity": {
                "path": IDENTITY.relative_to(ROOT).as_posix(), "sha256": sha256(IDENTITY)
            },
            "upstream_assertion_coverage": {
                "path": UPSTREAM_AUDIT.relative_to(ROOT).as_posix(),
                "sha256": sha256(UPSTREAM_AUDIT),
            },
            "candidate_sha256": sha256_bytes(candidate),
        },
        "execution": {
            "docker_image": image_label,
            "docker_image_id": image_id,
            "network": "none",
            "workers": 1,
            "max_heap_gib": 12,
            "timeout_seconds": 600,
            "toolchain": {
                "pinned": True,
                "version": TLAPLUS_TOOLS_VERSION,
                "sha256": TLAPLUS_TOOLS_SHA256,
            },
            "complete_exhaustive_search": True,
            **observed_graph,
        },
        "assertions": candidate_coverage,
        "result": {
            "passed": True,
            "all_pinned_upstream_assertions_preserved": True,
            "all_pinned_upstream_assertions_exercised": True,
            "no_assertion_violation_in_complete_graph": True,
            "graph_matches_unchanged_upstream": True,
        },
        "claims": {"official_pass": None, "calibration_acceptance": None},
    }


def render() -> bytes:
    return (json.dumps(build(), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = render()
    if args.check:
        if not DESTINATION.is_file() or DESTINATION.read_bytes() != content:
            raise SystemExit(f"stale candidate safety audit: {DESTINATION.relative_to(ROOT)}")
        return 0
    DESTINATION.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
