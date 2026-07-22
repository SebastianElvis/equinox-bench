#!/usr/bin/env python3
"""Extract exact labelled trace evidence for synchronous termination."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.projected_trace_basis import (  # noqa: E402
    enumerate_positive_traces,
    parse_dot_graph,
    project_graph,
)


TASK_ID = "synchronous-termination-abstraction"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/specifications/ewd840/SyncTerminationDetection.tla"
CONFIG = PACKAGE / "semantic-small.cfg"
CONTRACT = PACKAGE / "semantic-contract.yaml"
MANIFEST = PACKAGE / "breadth-task.yaml"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
IDENTITY = PACKAGE / "exact-source-identity.json"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
ACTION_AUDIT = PACKAGE / "action-reachability.json"
FROZEN_BASIS = ROOT / "trace-bases/synchronous-termination-abstraction-small-v1.json"
IMAGE_ID = "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"
SEED = 20260721
FP_INDEX = 0
STATES_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path}: expected YAML mapping")
    return value


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path}: expected JSON mapping")
    return value


def evidence(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def inspect_toolchain() -> dict[str, str]:
    image = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()
    require(image == IMAGE_ID, "Docker image ID differs")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum",
         IMAGE_ID, "/opt/tla/tla2tools.jar"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.split()[0]
    require(jar == TLAPLUS_TOOLS_SHA256, "TLA+ Tools JAR differs")
    return {"docker_image": IMAGE_ID, "docker_image_id": image,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION, "tla_tools_sha256": jar}


def select_module():
    path = ROOT / "scripts/select_action_covering_projected_traces.py"
    spec = importlib.util.spec_from_file_location("sync_trace_selector", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def negative_module():
    path = ROOT / "scripts/derive_negative_projected_traces.py"
    spec = importlib.util.spec_from_file_location("sync_negative_deriver", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate_inputs() -> tuple[dict[str, Any], dict[str, Any]]:
    contract = load_yaml(CONTRACT)
    manifest = load_yaml(MANIFEST)
    identity = load_json(IDENTITY)
    tasks = identity.get("tasks")
    require(isinstance(tasks, list) and len(tasks) == 1 and tasks[0].get("task_id") == TASK_ID,
            "exact identity task differs")
    task = tasks[0]
    require(task.get("classification") == "pass" and task.get("semantic_pass") is True,
            "exact identity did not pass")
    require(contract == {
        "schema_version": "1.0", "oracle_module": "SyncTerminationDetection",
        "candidate_module": "Solution", "constants": ["N"],
        "variables": ["active", "terminationDetected"], "init_operator": "Init",
        "next_operator": "Next", "allow_stuttering": True,
    }, "semantic contract differs")
    require(task.get("source_sha256") == sha256(SOURCE), "exact source hash differs")
    require(task.get("config_sha256") == sha256(PACKAGE / task["config_local_path"]),
            "exact source config hash differs")
    require(task.get("directions", {}).get("oracle_behavior_in_candidate", {}).get("distinct_states") == 129,
            "exact identity state count differs")
    local = {item["local_path"]: item["sha256"] for item in manifest.get("local_files", [])}
    require(local.get("upstream/specifications/ewd840/SyncTerminationDetection.tla") == sha256(SOURCE),
            "manifest source hash differs")
    require(load_yaml(DOSSIER).get("evidence", {}).get("gold_report", {}).get("sha256") == sha256(IDENTITY),
            "finite dossier is not bound to task-local identity")
    return contract, task


def source_actions() -> list[dict[str, Any]]:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r"(?ms)^Next\s*==\s*(.*?)^vars\s*==", text)
    require(match is not None, "source Next body is not unique")
    records = []
    base_line = text[:match.start(1)].count("\n") + 1
    for offset, line in enumerate(match.group(1).splitlines()):
        stripped = line.strip()
        if not stripped.startswith("\\/"):
            continue
        expression = stripped[2:].strip()
        if ":" in expression:
            expression = expression.rsplit(":", 1)[1].strip()
        name_match = re.match(r"([A-Za-z][A-Za-z0-9_]*)", expression)
        require(name_match is not None, "source action disjunct cannot be parsed")
        records.append({"name": name_match.group(1), "line": base_line + offset,
                        "text": stripped})
    require([item["name"] for item in records] == ["Terminate", "Wakeup", "DetectTermination"],
            "source Next disjunct inventory differs")
    signatures = {
        name: [part.strip() for part in raw.split(",") if part.strip()]
        for name, raw in re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\(([^)]*)\)\s*==", text)
    }
    require(signatures.get("Terminate") == ["i"] and signatures.get("Wakeup") == ["i", "j"],
            "parameterized source action signatures differ")
    require(re.search(r"(?m)^DetectTermination\s*==", text) is not None,
            "nullary source action definition is absent")
    return records


def extract() -> tuple[dict[str, Any], dict[str, Any]]:
    contract, identity_task = validate_inputs()
    actions = source_actions()
    wrapper = "\n".join([
        "---------------- MODULE ProjectedTraceBasis ----------------",
        "EXTENDS SyncTerminationDetection",
        "TraceInit == Init",
        "TraceNext == Next",
        "ProjectedState == <<active, terminationDetected>>",
        "=============================================================",
        "",
    ])
    with tempfile.TemporaryDirectory(prefix="sync-termination-traces-") as raw:
        work = Path(raw)
        (work / "ProjectedTraceBasis.tla").write_text(wrapper, encoding="utf-8")
        (work / "ProjectedTraceBasis.cfg").write_bytes(
            CONFIG.read_bytes() + b"\nINIT TraceInit\nNEXT TraceNext\nCHECK_DEADLOCK FALSE\n"
        )
        graph_path = work / "graph.dot"
        command = [
            "docker", "run", "--rm", "--network", "none", "--cpus", "8", "--memory", "16g",
            "-v", f"{work}:/work", "-v", f"{SOURCE.parent}:/source:ro", "-w", "/work",
            "--entrypoint", "java", IMAGE_ID, "-DTLA-Library=/source", "-cp", "/opt/tla/tla2tools.jar",
            "tlc2.TLC", "-cleanup", "-workers", "1", "-fp", str(FP_INDEX), "-seed", str(SEED),
            "-deadlock", "-config", "ProjectedTraceBasis.cfg", "-dump", "dot,actionlabels,snapshot",
            graph_path.name, "ProjectedTraceBasis",
        ]
        with exclusive_host_probe_lock():
            toolchain = inspect_toolchain()
            run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        output = run.stdout + "\n" + run.stderr
        require(run.returncode == 0, "TLC graph extraction failed: " + output[-2000:])
        counts = STATES_RE.search(output)
        depth_match = DEPTH_RE.search(output)
        require(counts is not None and depth_match is not None, "TLC did not exhaust the graph")
        generated, distinct = map(int, counts.groups())
        depth = int(depth_match.group(1))
        require((generated, distinct, depth) == (3722, 129, 1), "exact direct graph counts differ")
        require(graph_path.is_file() and graph_path.stat().st_size < 16 * 1024 * 1024,
                "exact DOT graph is absent or too large")
        raw_graph = parse_dot_graph(graph_path.read_text(encoding="utf-8"))
        require(len(raw_graph.states) == distinct, "DOT state count differs")
        projected = project_graph(raw_graph, contract["variables"])
        traces = enumerate_positive_traces(raw_graph, projected, count=20, max_depth=4)
    payload = {
        "schema_version": "1.0", "artifact_kind": "bounded_projected_trace_basis",
        "diagnostic_only": True, "official_pass": None, "task_id": TASK_ID,
        "projection": {"variables": contract["variables"],
                       "auxiliary_state_semantics": "exhaust_full_graph_then_existentially_merge_projection"},
        "determinism": {"seed": SEED, "fingerprint_polynomial_index": FP_INDEX, "workers": 1,
                        "trace_order": "breadth_first_sorted_action_target"},
        "limits": {"timeout_seconds": 120, "max_raw_states": 5000,
                   "max_graph_bytes": 16 * 1024 * 1024,
                   "requested_positive_traces": 20, "max_trace_depth": 4},
        "exhaustion": {"states_generated": generated, "distinct_raw_states": distinct,
                       "states_left_on_queue": 0, "search_depth": depth},
        "projected_graph": projected,
        "positive_traces": traces, "trace_shortfall": 20 - len(traces),
        "provenance": {"generator": evidence(Path(__file__).resolve()), "manifest": evidence(MANIFEST),
                       "semantic_contract": evidence(CONTRACT), "semantic_small_config": evidence(CONFIG),
                       "finite_evaluation_dossier": evidence(DOSSIER), "exact_source_identity": evidence(IDENTITY),
                       "source_modules": [{"role": "root", **evidence(SOURCE)}], "toolchain": toolchain},
        "claims": {"machine_extracted_from_exhausted_oracle_graph": True,
                   "unbounded_completeness": False, "official_benchmark_pass": None},
    }
    payload = select_module().select(payload)
    require(len(payload["projected_graph"]["states"]) == 129
            and len(payload["projected_graph"]["edges"]) == 1025
            and set(payload["projected_graph"]["actions"]) == {item["name"] for item in actions},
            "projected labelled graph counts differ")
    frozen_graph = load_json(FROZEN_BASIS).get("projected_graph", {})
    edge_key = lambda item: (item["from_state_id"], item["action"], item["to_state_id"])
    require(payload["projected_graph"]["states"] == frozen_graph.get("states")
            and set(payload["projected_graph"]["initial_state_ids"]) == set(frozen_graph.get("initial_state_ids", []))
            and {edge_key(item) for item in payload["projected_graph"]["edges"]} ==
                {edge_key(item) for item in frozen_graph.get("edges", [])},
            "fresh exact graph differs from frozen machine extraction")
    payload["provenance"]["frozen_machine_extraction_cross_check"] = evidence(FROZEN_BASIS)
    edge_counts = Counter(item["action"] for item in payload["projected_graph"]["edges"])
    action_records = []
    for item in actions:
        ids = [trace["trace_id"] for trace in payload["positive_traces"]
               if any(step["action"] == item["name"] for step in trace["steps"])]
        require(edge_counts[item["name"]] > 0 and ids, f"source action is unreachable: {item['name']}")
        action_records.append({**item, "projected_edge_count": edge_counts[item["name"]],
                               "reachable_in_exact_graph": True, "positive_trace_ids": ids})
    action_audit = {
        "schema_version": "1.0", "artifact_kind": "exact_source_action_reachability",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "coverage": {"source_disjunct_count": 3, "reachable_disjunct_count": 3,
                     "unreachable_disjunct_count": 0, "reachable_actions": sorted(edge_counts),
                     "unreachable_actions": [], "every_required_action_reachable": True,
                     "every_reachable_action_has_positive_trace": True},
        "source_actions": action_records,
        "identity_reconciliation": {"direct_next_states_generated": generated,
                                    "identity_states_generated_per_direction": 3851,
                                    "generated_state_delta": 129,
                                    "distinct_state_graph_identical": True,
                                    "exact_scope_identical": True,
                                    "identity_distinct_states": identity_task["directions"]["oracle_behavior_in_candidate"]["distinct_states"],
                                    "identity_search_depth": identity_task["directions"]["oracle_behavior_in_candidate"]["depth"],
                                    "reason": "the identity wrapper adds one explicit observable-state stuttering successor attempt per distinct state"},
        "provenance": {"generator": evidence(Path(__file__).resolve()), "source": evidence(SOURCE),
                       "exact_config": evidence(CONFIG), "exact_source_identity": evidence(IDENTITY),
                       "finite_evaluation_dossier": evidence(DOSSIER), "projected_trace_basis": None,
                       "toolchain": toolchain},
    }
    return payload, action_audit


def rendered() -> tuple[bytes, bytes]:
    positive, action = extract()
    positive_bytes = (json.dumps(positive, indent=2, sort_keys=True) + "\n").encode()
    action["provenance"]["projected_trace_basis"] = {
        "path": POSITIVE.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(positive_bytes).hexdigest()
    }
    action_bytes = (json.dumps(action, indent=2, sort_keys=True) + "\n").encode()
    return positive_bytes, action_bytes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    positive, action = rendered()
    if args.check:
        if not POSITIVE.is_file() or POSITIVE.read_bytes() != positive:
            raise SystemExit(f"stale projected trace basis: {POSITIVE.relative_to(ROOT)}")
        if not ACTION_AUDIT.is_file() or ACTION_AUDIT.read_bytes() != action:
            raise SystemExit(f"stale action reachability: {ACTION_AUDIT.relative_to(ROOT)}")
    else:
        POSITIVE.write_bytes(positive)
        ACTION_AUDIT.write_bytes(action)
    negative = negative_module().rendered(POSITIVE)
    if args.check:
        if not NEGATIVE.is_file() or NEGATIVE.read_bytes() != negative:
            raise SystemExit(f"stale negative trace basis: {NEGATIVE.relative_to(ROOT)}")
    else:
        NEGATIVE.write_bytes(negative)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
