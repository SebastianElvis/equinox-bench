#!/usr/bin/env python3
"""Audit exact configured ArmoniK properties and task-name symmetry."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.projected_trace_basis import parse_dot_graph, project_graph  # noqa: E402


TASK_ID = "armonik-task-processing-1"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/specs/TaskProcessing1.tla"
UPSTREAM_CONFIG = PACKAGE / "upstream/specs/TaskProcessing1.cfg"
MANIFEST = PACKAGE / "breadth-task.yaml"
IDENTITY = ROOT / "registry/declared-surface-armonik-task-processing-1-exact-config-v1.json"
OUTPUT = PACKAGE / "candidate-property-robustness-audit.json"
IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
TASKS = ("t", "u", "v")
STATES_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def reference(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def validate_inputs() -> dict[str, Any]:
    expected_config = """CONSTANTS
    Task = {t, u, v}
    IsDenumerableSet <- IsFiniteSet

SPECIFICATION
    Spec

INVARIANTS
    TypeOk

PROPERTY
    PermanentFinalization
    EventualDeallocation
    EventualProcessing
    EventualFinalization
    EventualQuiescence
"""
    if UPSTREAM_CONFIG.read_text(encoding="utf-8") != expected_config:
        raise ValueError("exact upstream configured properties differ")
    report = load_json(IDENTITY)
    tasks = report.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1 or tasks[0].get("task_id") != TASK_ID:
        raise ValueError("exact identity task differs")
    task = tasks[0]
    if (task.get("classification") != "pass" or task.get("semantic_pass") is not True
            or task.get("source_sha256") != sha256(SOURCE)
            or task.get("config_sha256") != sha256(UPSTREAM_CONFIG)):
        raise ValueError("exact identity did not pass on current source/config")
    inspected = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if inspected != IMAGE_ID:
        raise ValueError("Docker image ID differs")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum",
         IMAGE_ID, "/opt/tla/tla2tools.jar"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("TLA+ Tools JAR differs")
    return task


def exact_solution(task: dict[str, Any]) -> bytes:
    source = SOURCE.read_bytes()
    matches = list(re.finditer(rb"(?m)^-+ MODULE TaskProcessing1 -+$", source))
    if len(matches) != 1:
        raise ValueError("source module header is not unique")
    match = matches[0]
    candidate = (source[:match.start()]
                 + match.group(0).replace(b"TaskProcessing1", b"Solution", 1)
                 + source[match.end():])
    if hashlib.sha256(candidate).hexdigest() != task.get("header_rename", {}).get("candidate_sha256"):
        raise ValueError("exact candidate hash differs")
    return candidate


def run_tlc(work: Path, module: str) -> tuple[dict[str, Any], dict[str, Any]]:
    graph_name = f"{module}.dot"
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8", "--memory", "16g",
        "-v", f"{work}:/model", "-w", "/model", "--entrypoint", "java", IMAGE_ID,
        "-Xmx12g", "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-fp", "0", "-seed", "20260722", "-coverage", "1",
        "-dump", "dot,actionlabels", graph_name, "-config", UPSTREAM_CONFIG.name, module,
    ]
    run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
    output = run.stdout + "\n" + run.stderr
    forbidden = ("Error: The behavior up to this point is:", "Temporal properties were violated",
                 "Deadlock reached", "Invariant TypeOk is violated")
    counts = STATES_RE.findall(output)
    depths = DEPTH_RE.findall(output)
    if run.returncode != 0 or not counts or not depths or any(item in output for item in forbidden):
        raise ValueError(f"exact configured TLC run failed: {module}: {output[-2000:]}")
    generated, distinct = map(int, counts[-1])
    depth = int(depths[-1])
    if (generated, distinct, depth) != (1123, 216, 6):
        raise ValueError(f"exact configured graph counts differ: {module}")
    graph_path = work / graph_name
    if not graph_path.is_file() or graph_path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError(f"configured DOT graph is absent or too large: {module}")
    graph = project_graph(parse_dot_graph(graph_path.read_text(encoding="utf-8")), ["taskState"])
    if len(graph["states"]) != 216:
        raise ValueError("configured projected graph state count differs")
    return {
        "states_generated": generated, "distinct_states": distinct, "search_depth": depth,
        "states_left_on_queue": 0, "complete_exhaustive_search": True, "exit_code": 0,
        "configured_specification": "Spec", "configured_invariants": ["TypeOk"],
        "configured_temporal_properties": ["PermanentFinalization", "EventualDeallocation",
                                            "EventualProcessing", "EventualFinalization",
                                            "EventualQuiescence"],
        "configured_safety_verdict": "pass", "configured_liveness_verdict": "pass",
    }, graph


def graph_signature(graph: dict[str, Any]) -> tuple[set[Any], set[Any], set[Any]]:
    states = {(item["state_id"], item["values"]["taskState"]) for item in graph["states"]}
    edges = {(item["from_state_id"], item["action"], item["to_state_id"])
             for item in graph["edges"]}
    return states, edges, set(graph["initial_state_ids"])


def task_state(value: str) -> tuple[str, str, str]:
    pairs = dict(re.findall(r"\b(t|u|v)\s*:>\s*\"(TASK_[A-Z]+)\"", value))
    if set(pairs) != set(TASKS):
        raise ValueError("unexpected exact taskState rendering")
    return tuple(pairs[item] for item in TASKS)


def prove_permutations(graph: dict[str, Any]) -> dict[str, Any]:
    semantics = {item["state_id"]: task_state(item["values"]["taskState"])
                 for item in graph["states"]}
    reverse = {value: state_id for state_id, value in semantics.items()}
    if len(reverse) != len(semantics):
        raise ValueError("task-state semantics are not unique")
    edges = {(item["from_state_id"], item["action"], item["to_state_id"])
             for item in graph["edges"]}
    initial = set(graph["initial_state_ids"])
    proofs = []
    for permutation in itertools.permutations(range(3)):
        state_map = {}
        for state_id, values in semantics.items():
            transformed = [""] * 3
            for old, new in enumerate(permutation):
                transformed[new] = values[old]
            target = reverse.get(tuple(transformed))
            if target is None:
                raise ValueError("task permutation leaves the exact state set")
            state_map[state_id] = target
        mapped_edges = {(state_map[source], action, state_map[target])
                        for source, action, target in edges}
        proof = {
            "permutation": {TASKS[index]: TASKS[permutation[index]] for index in range(3)},
            "state_bijection": len(set(state_map.values())) == 216,
            "labelled_edge_set_preserved": mapped_edges == edges,
            "initial_state_set_preserved": {state_map[item] for item in initial} == initial,
            "map_sha256": sha256_bytes(json.dumps(state_map, sort_keys=True).encode()),
        }
        if not all(proof[key] is True for key in
                   ("state_bijection", "labelled_edge_set_preserved", "initial_state_set_preserved")):
            raise ValueError("task permutation is not an exact graph automorphism")
        proofs.append(proof)
    return {"scope": {"Task": ["t", "u", "v"]}, "permutation_count": 6,
            "permutations": proofs, "all_permutations_pass": True,
            "bounded_task_name_permutation_robustness": "pass",
            "alternate_upstream_finite_scope_available": False,
            "cross_scope_robustness": None}


def build() -> dict[str, Any]:
    task = validate_inputs()
    with tempfile.TemporaryDirectory(prefix="armonik-properties-") as raw:
        work = Path(raw)
        for path in (PACKAGE / "upstream/specs").glob("*.tla"):
            shutil.copy2(path, work / path.name)
        for path in (PACKAGE / "upstream/external/community-modules/modules").glob("*.tla"):
            shutil.copy2(path, work / path.name)
        shutil.copy2(UPSTREAM_CONFIG, work / UPSTREAM_CONFIG.name)
        (work / "Solution.tla").write_bytes(exact_solution(task))
        with exclusive_host_probe_lock():
            source_result, source_graph = run_tlc(work, "TaskProcessing1")
            candidate_result, candidate_graph = run_tlc(work, "Solution")
    if source_result != candidate_result or graph_signature(source_graph) != graph_signature(candidate_graph):
        raise ValueError("source and exact candidate configured results differ")
    return {
        "schema_version": "1.0", "artifact_kind": "exact_candidate_property_robustness_audit",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "configured_candidate": {"source": source_result, "candidate": candidate_result,
                                 "source_candidate_result_match": True,
                                 "source_candidate_projected_graph_match": True,
                                 "safety_gate": "pass",
                                 "liveness_under_configured_fairness_gate": "pass"},
        "task_name_permutation_robustness": prove_permutations(source_graph),
        "fairness_discrimination": {
            "status": "unsupported_by_pinned_upstream_artifact",
            "source_authored_unfair_configuration_available": False,
            "derived_fairness_configuration_created": False,
            "gate": "pending",
        },
        "source_negative_controls": {
            "status": "unsupported_by_pinned_upstream_artifact",
            "source_authored_mutants_or_bad_variants_available": False,
            "invented_mutants_created": False,
            "gate": "pending",
        },
        "provenance": {"generator": reference(Path(__file__).resolve()),
                       "manifest": reference(MANIFEST), "source": reference(SOURCE),
                       "exact_upstream_config": reference(UPSTREAM_CONFIG),
                       "exact_source_identity": reference(IDENTITY),
                       "toolchain": {"docker_image": IMAGE_ID, "docker_image_id": IMAGE_ID,
                                     "network": "none", "workers": 1,
                                     "tla_tools_version": TLAPLUS_TOOLS_VERSION,
                                     "tla_tools_sha256": TLAPLUS_TOOLS_SHA256}},
        "claims": {"official_pass": None, "calibration_acceptance": None,
                   "unbounded_correctness": False},
    }


def rendered() -> bytes:
    return (json.dumps(build(), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = rendered()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale ArmoniK property audit: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
