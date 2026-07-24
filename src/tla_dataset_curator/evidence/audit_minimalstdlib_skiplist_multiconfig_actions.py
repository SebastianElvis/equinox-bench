#!/usr/bin/env python3
"""Audit skip-list action reachability under every pinned upstream config."""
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

import yaml


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.task_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.toolchain import ACTION_COVERAGE_RE  # noqa: E402


TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
UPSTREAM = PACKAGE / "upstream/tlaplus/lockfree_skiplist"
SOURCE = UPSTREAM / "LockfreeSkiplist.tla"
MANIFEST = PACKAGE / "task.yaml"
IDENTITY = PACKAGE / "exact-source-identity.json"
EXACT_ACTIONS = PACKAGE / "action-reachability.json"
DESTINATION = PACKAGE / "multi-config-action-reachability.json"
SCRIPT = Path(__file__).resolve()
PINNED_IMAGE_ID = "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"
CONFIG_NAMES = (
    "LockfreeSkiplist_deadlock.cfg",
    "LockfreeSkiplist_interrupt_reentrancy.cfg",
    "LockfreeSkiplist_liveness.cfg",
    "LockfreeSkiplist_remove_liveness.cfg",
    "LockfreeSkiplist_remove_mark_livelock.cfg",
)
STATS_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue\.")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)\.")


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ACTION_HELPERS = _load(
    ROOT / "src/tla_dataset_curator/evidence/build_minimalstdlib_skiplist_action_reachability.py",
    "skiplist_action_helpers",
)
PROPERTY_HELPERS = _load(
    ROOT / "src/tla_dataset_curator/evidence/run_minimalstdlib_skiplist_property_audit.py",
    "skiplist_property_helpers",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def committed(path: Path) -> bytes:
    relative = path.relative_to(ROOT).as_posix()
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"], cwd=ROOT, check=True, capture_output=True
    )
    if not path.is_file() or path.read_bytes() != result.stdout:
        raise ValueError(f"committed upstream input has worktree drift: {relative}")
    return result.stdout


def validate_image(image: str) -> tuple[str, str]:
    image_id = subprocess.run(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if image_id != PINNED_IMAGE_ID:
        raise ValueError("Docker image differs from the exact-identity image")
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
        raise ValueError("Docker image contains the wrong TLA+ Tools JAR")
    return image_id, jar


def run_actions(
    work: Path,
    *,
    module: str,
    config_name: str,
    image_id: str,
    required_actions: list[str],
    timeout_seconds: int,
) -> dict[str, Any]:
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8",
        "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
        "--entrypoint", "java", image_id, "-Xmx12g", "-cp",
        "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-coverage", "1", "-config", config_name, module,
    ]
    with exclusive_host_probe_lock():
        run = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, timeout=timeout_seconds
        )
    output = run.stdout + "\n" + run.stderr
    stats = STATS_RE.search(output)
    depth = DEPTH_RE.search(output)
    forbidden = (
        "Error: The behavior up to this point is:",
        "Invariant ",
        "Temporal properties were violated",
        "Deadlock reached",
    )
    if (
        run.returncode != 0
        or stats is None
        or depth is None
        or any(marker in output for marker in forbidden)
    ):
        raise ValueError(f"TLC did not exhaust cleanly: {module}/{config_name}")
    raw = {name: int(count) for name, count in ACTION_COVERAGE_RE.findall(output)}
    return {
        "states_generated": int(stats.group(1)),
        "distinct_states": int(stats.group(2)),
        "search_depth": int(depth.group(1)),
        "states_left_on_queue": 0,
        "action_counts": {name: raw.get(name, 0) for name in required_actions},
        "complete_exhaustive_search": True,
        "exit_code": 0,
    }


def build(*, image: str, timeout_seconds: int) -> dict[str, Any]:
    source_bytes = committed(SOURCE)
    committed(MANIFEST)
    committed(IDENTITY)
    committed(EXACT_ACTIONS)
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    config_hashes = {
        item["local_path"]: item["sha256"]
        for item in manifest["local_files"]
        if item["role"] == "config"
    }
    configs = [UPSTREAM / name for name in CONFIG_NAMES]
    for config in configs:
        committed(config)
        local_path = config.relative_to(PACKAGE).as_posix()
        if config_hashes.get(local_path) != sha256(config):
            raise ValueError(f"manifest config hash differs: {config.name}")

    disjuncts = ACTION_HELPERS.source_disjuncts(source_bytes.decode("utf-8"))
    required_actions = [item["name"] for item in disjuncts]
    if len(required_actions) != 21 or len(set(required_actions)) != 21:
        raise ValueError("expected exactly 21 unique ThreadStep disjuncts")
    exact_actions = json.loads(EXACT_ACTIONS.read_text(encoding="utf-8"))
    exact_missing = exact_actions["coverage"]["unreachable_actions"]
    if exact_missing != ["RemoveBottomStolenByOther", "RemoveMarkGotoRetry"]:
        raise ValueError("the exact deadlock graph gap changed")

    candidate = PROPERTY_HELPERS.exact_candidate()
    image_id, jar = validate_image(image)
    cases: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="tlabench-skiplist-actions-") as raw:
        base = Path(raw)
        source_work = base / "source"
        candidate_work = base / "candidate"
        shutil.copytree(UPSTREAM, source_work)
        shutil.copytree(UPSTREAM, candidate_work)
        (candidate_work / SOURCE.name).unlink()
        (candidate_work / "Solution.tla").write_bytes(candidate)
        for config in configs:
            print(f"audit {config.name}: source", file=sys.stderr, flush=True)
            source_result = run_actions(
                source_work,
                module="LockfreeSkiplist",
                config_name=config.name,
                image_id=image_id,
                required_actions=required_actions,
                timeout_seconds=timeout_seconds,
            )
            print(f"audit {config.name}: candidate", file=sys.stderr, flush=True)
            candidate_result = run_actions(
                candidate_work,
                module="Solution",
                config_name=config.name,
                image_id=image_id,
                required_actions=required_actions,
                timeout_seconds=timeout_seconds,
            )
            if source_result != candidate_result:
                raise ValueError(f"source/candidate action evidence differs: {config.name}")
            cases.append(
                {
                    "case_id": config.stem.removeprefix("LockfreeSkiplist_"),
                    "config": {**reference(config), "bytes_unchanged": True},
                    "source": source_result,
                    "candidate": candidate_result,
                    "source_candidate_exact_match": True,
                }
            )

    aggregate = {name: 0 for name in required_actions}
    reachable_configs = {name: [] for name in required_actions}
    for case in cases:
        for name, count in case["source"]["action_counts"].items():
            aggregate[name] += count
            if count > 0:
                reachable_configs[name].append(case["case_id"])
    missing = sorted(name for name, count in aggregate.items() if count == 0)
    recovered = sorted(set(exact_missing) - set(missing))
    still_missing = sorted(set(exact_missing) & set(missing))
    if recovered != ["RemoveBottomStolenByOther"]:
        raise ValueError("unexpected action recovered outside the exact deadlock scope")
    if still_missing != ["RemoveMarkGotoRetry"]:
        raise ValueError("unexpected remaining action gap")

    return {
        "schema_version": "1.0",
        "artifact_kind": "unchanged_upstream_multiconfig_action_reachability",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": TASK_ID,
        "generation": {
            "generator": reference(SCRIPT),
            "source_or_config_modified": False,
            "invented_scope": False,
            "full_graphs_persisted": False,
            "action_counts_from": "TLC_coverage_1_operator_counts",
        },
        "provenance": {
            "source": reference(SOURCE),
            "manifest": reference(MANIFEST),
            "exact_identity": reference(IDENTITY),
            "exact_deadlock_action_reachability": reference(EXACT_ACTIONS),
            "docker_image_id": image_id,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION,
            "tla_tools_sha256": jar,
        },
        "execution": {
            "network": "none",
            "workers": 1,
            "cpus": 8,
            "memory_gib": 16,
            "max_heap_gib": 12,
            "timeout_seconds_per_run": timeout_seconds,
            "source_candidate_runs": len(cases) * 2,
        },
        "required_actions": [
            {**item, "reachable_config_ids": reachable_configs[item["name"]]}
            for item in disjuncts
        ],
        "cases": cases,
        "aggregate_source_counts": aggregate,
        "aggregate_candidate_counts": dict(aggregate),
        "summary": {
            "pinned_config_count": len(cases),
            "required_action_count": len(required_actions),
            "reachable_action_count": len(required_actions) - len(missing),
            "missing_action_count": len(missing),
            "missing_in_exact_deadlock_config": exact_missing,
            "recovered_by_other_pinned_configs": recovered,
            "missing_in_all_pinned_configs": missing,
            "every_required_action_reachable": not missing,
        },
        "calibration_eligibility": {
            "every_required_action_gate": "fail",
            "accepted_calibration_eligible": False,
            "reason": "RemoveMarkGotoRetry is unreachable in every unchanged upstream finite config",
            "replacement_or_upstream_fix_required": True,
            "invented_scope_permitted": False,
        },
        "claims": {
            "all_ten_source_candidate_runs_exhausted": True,
            "source_candidate_action_counts_match": True,
            "all_config_bytes_unchanged": True,
            "unbounded_action_unreachability": False,
            "official_benchmark_pass": None,
        },
    }


def rendered(*, image: str, timeout_seconds: int) -> bytes:
    return (
        json.dumps(build(image=image, timeout_seconds=timeout_seconds), indent=2, sort_keys=True)
        + "\n"
    ).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DESTINATION)
    parser.add_argument("--image", default=PINNED_IMAGE_ID)
    parser.add_argument("--timeout-seconds", type=int, default=600)
    args = parser.parse_args()
    args.output.write_bytes(rendered(image=args.image, timeout_seconds=args.timeout_seconds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
