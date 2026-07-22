#!/usr/bin/env python3
"""Audit the exact synchronous-termination candidate and participant symmetry."""
from __future__ import annotations

import argparse
import hashlib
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
from tla_agent_bench.toolchain import ACTION_COVERAGE_RE  # noqa: E402


TASK_ID = "synchronous-termination-abstraction"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
UPSTREAM = PACKAGE / "upstream/specifications/ewd840"
SOURCE = UPSTREAM / "SyncTerminationDetection.tla"
CONFIG = UPSTREAM / "SyncTerminationDetection.cfg"
MANIFEST = PACKAGE / "breadth-task.yaml"
CONTRACT = PACKAGE / "semantic-contract.yaml"
IDENTITY = ROOT / "registry/declared-surface-synchronous-termination-abstraction-exact-config-v1.json"
OUTPUT = PACKAGE / "candidate-property-robustness-audit.json"
SCRIPT = Path(__file__).resolve()
PINNED_IMAGE_ID = "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"
HEADER_RE = re.compile(rb"(?m)^-+ MODULE SyncTerminationDetection -+$")
STATS_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue\.")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)\.")
PREDICATE_COVERAGE_RE = re.compile(
    r"<(?P<name>[A-Za-z][A-Za-z0-9_]*) line \d+, col \d+ to line \d+, "
    r"col \d+ of module (?P<module>[A-Za-z][A-Za-z0-9_]*)>\n"
    r"\s+line \d+, col \d+ to line \d+, col \d+ of module "
    r"(?P=module): (?P<count>\d+)"
)
DIRECTIVE_RE = re.compile(r"^(SPECIFICATION|INVARIANTS?|PROPERTIES?)\b(.*)$")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def reference(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def committed(path: Path) -> bytes:
    relative = path.relative_to(ROOT).as_posix()
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"], cwd=ROOT, check=True, capture_output=True
    )
    if not path.is_file() or path.read_bytes() != result.stdout:
        raise ValueError(f"committed input has worktree drift: {relative}")
    return result.stdout


def parse_config(config: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"constants": {}, "specification": None, "invariants": [], "properties": []}
    active: str | None = None
    for raw in config.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(r"\*"):
            continue
        if line == "CONSTANTS":
            active = "CONSTANTS"
            continue
        match = DIRECTIVE_RE.match(line)
        if match:
            directive, rest = match.groups()
            active = directive.rstrip("S")
            names = rest.split()
        elif active == "CONSTANTS" and "=" in line:
            name, value = (item.strip() for item in line.split("=", 1))
            result["constants"][name] = int(value)
            continue
        elif active in {"INVARIANT", "PROPERTIE", "PROPERTI", "PROPERTY"}:
            names = line.split()
        elif active == "SPECIFICATION":
            names = line.split()
        else:
            active = None
            continue
        if active == "SPECIFICATION":
            if len(names) != 1:
                continue
            result["specification"] = names[0]
            active = None
        elif active == "INVARIANT":
            result["invariants"].extend(names)
        else:
            result["properties"].extend(names)
    # The plural normalization above is intentionally checked against the
    # exact upstream file rather than accepted as a permissive parser.
    if result != {
        "constants": {"N": 7},
        "specification": "Spec",
        "invariants": ["TypeOK", "TDCorrect"],
        "properties": ["Quiescence", "Liveness"],
    }:
        raise ValueError(f"unexpected exact upstream config directives: {result}")
    return result


def exact_candidate(source: bytes, identity: dict[str, Any]) -> bytes:
    tasks = [item for item in identity.get("tasks", []) if item.get("task_id") == TASK_ID]
    if len(tasks) != 1:
        raise ValueError("exact identity record is missing or ambiguous")
    task = tasks[0]
    rename = task.get("header_rename", {})
    if task.get("classification") != "pass" or task.get("semantic_pass") is not True:
        raise ValueError("exact identity did not pass")
    if task.get("config_sha256") != sha256(CONFIG) or task.get("source_sha256") != sha256(SOURCE):
        raise ValueError("exact identity input hashes differ")
    matches = list(HEADER_RE.finditer(source))
    if len(matches) != 1:
        raise ValueError("source module header is ambiguous")
    match = matches[0]
    renamed_header = match.group(0).replace(b"SyncTerminationDetection", b"Solution", 1)
    candidate = source[: match.start()] + renamed_header + source[match.end() :]
    if rename.get("reversible_header_only") is not True:
        raise ValueError("identity candidate is not a reversible header-only rename")
    if rename.get("candidate_sha256") != sha256_bytes(candidate):
        raise ValueError("header-only candidate hash differs")
    return candidate


def validate_image(image: str) -> tuple[str, str]:
    image_id = subprocess.run(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if image_id != PINNED_IMAGE_ID:
        raise ValueError("Docker image differs from the exact identity image")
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


def run_tlc(
    work: Path, *, module: str, image_id: str, timeout_seconds: int
) -> tuple[dict[str, Any], dict[str, Any]]:
    graph_name = f"{module}.dot"
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8",
        "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
        "--entrypoint", "java", image_id, "-Xmx12g", "-cp",
        "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-fp", "0", "-seed", "20260722", "-coverage", "1",
        "-dump", "dot,actionlabels", graph_name,
        "-config", CONFIG.name, module,
    ]
    with exclusive_host_probe_lock():
        run = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, timeout=timeout_seconds
        )
    output = run.stdout + "\n" + run.stderr
    stats_matches = list(STATS_RE.finditer(output))
    depth_matches = list(DEPTH_RE.finditer(output))
    forbidden = (
        "Error: The behavior up to this point is:",
        "Invariant ",
        "Temporal properties were violated",
        "Deadlock reached",
    )
    if (
        run.returncode != 0
        or not stats_matches
        or not depth_matches
        or any(marker in output for marker in forbidden)
    ):
        raise ValueError(f"configured TLC run did not pass: {module}")
    # Progress lines use thousands separators and can contain a suffix that
    # also matches the summary pattern. The final ungrouped summary is the
    # authoritative exhaustion count.
    stats = stats_matches[-1]
    depth = depth_matches[-1]
    graph_path = work / graph_name
    if not graph_path.is_file() or graph_path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError(f"configured graph is missing or too large: {module}")
    parsed = parse_dot_graph(graph_path.read_text(encoding="utf-8"))
    graph = project_graph(parsed, ["active", "terminationDetected"])
    action_counts = {name: int(count) for name, count in ACTION_COVERAGE_RE.findall(output)}
    predicates = {
        match.group("name"): int(match.group("count"))
        for match in PREDICATE_COVERAGE_RE.finditer(output)
    }
    result = {
        "states_generated": int(stats.group(1)),
        "distinct_states": int(stats.group(2)),
        "search_depth": int(depth.group(1)),
        "states_left_on_queue": 0,
        "action_counts": {
            name: action_counts.get(name, 0)
            for name in ("Terminate", "Wakeup", "DetectTermination")
        },
        "configured_invariant_coverage": {
            name: predicates.get(name, 0) for name in ("TypeOK", "TDCorrect")
        },
        "configured_temporal_properties_checked": ["Quiescence", "Liveness"],
        "temporal_operator_coverage_counters_emitted": False,
        "complete_exhaustive_search": True,
        "configured_safety_verdict": "pass",
        "configured_liveness_verdict": "pass",
        "exit_code": 0,
    }
    if len(graph["states"]) != result["distinct_states"]:
        raise ValueError("DOT graph state count differs from TLC summary")
    return result, graph


def graph_signature(graph: dict[str, Any]) -> tuple[set[tuple[Any, ...]], set[tuple[Any, ...]], set[tuple[Any, ...]]]:
    states = {
        (item["state_id"], item["values"]["active"], item["values"]["terminationDetected"])
        for item in graph["states"]
    }
    edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in graph["edges"]
    }
    initial = {(item,) for item in graph["initial_state_ids"]}
    return states, edges, initial


def parse_active(value: str) -> tuple[bool, ...]:
    pairs = [(int(index), truth == "TRUE") for index, truth in re.findall(r"(\d+)\s*:>\s*(TRUE|FALSE)", value)]
    if [index for index, _truth in pairs] != list(range(7)):
        raise ValueError(f"unexpected N=7 active function: {value!r}")
    return tuple(truth for _index, truth in pairs)


def prove_participant_permutations(graph: dict[str, Any]) -> dict[str, Any]:
    state_values: dict[str, tuple[tuple[bool, ...], str]] = {}
    by_values: dict[tuple[tuple[bool, ...], str], str] = {}
    for item in graph["states"]:
        semantic = (parse_active(item["values"]["active"]), item["values"]["terminationDetected"])
        if semantic in by_values:
            raise ValueError("duplicate semantic projected state")
        state_values[item["state_id"]] = semantic
        by_values[semantic] = item["state_id"]
    edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in graph["edges"]
    }
    initial = set(graph["initial_state_ids"])
    proofs = []
    for other in range(1, 7):
        state_map: dict[str, str] = {}
        for state_id, (active, detected) in state_values.items():
            transformed = list(active)
            transformed[0], transformed[other] = transformed[other], transformed[0]
            target = by_values.get((tuple(transformed), detected))
            if target is None:
                raise ValueError(f"participant swap 0<->{other} leaves the state set")
            state_map[state_id] = target
        transformed_edges = {
            (state_map[source], action, state_map[target])
            for source, action, target in edges
        }
        transformed_initial = {state_map[state_id] for state_id in initial}
        rows = [{"from": key, "to": state_map[key]} for key in sorted(state_map)]
        proof = {
            "generator": f"swap_participants_0_and_{other}",
            "state_bijection": len(set(state_map.values())) == len(state_map),
            "labelled_edge_set_preserved": transformed_edges == edges,
            "initial_state_set_preserved": transformed_initial == initial,
            "map_sha256": sha256_bytes(
                json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ),
        }
        if not all(proof[key] is True for key in (
            "state_bijection", "labelled_edge_set_preserved", "initial_state_set_preserved"
        )):
            raise ValueError(f"participant generator failed: {proof['generator']}")
        proofs.append(proof)
    return {
        "scope": {"N": 7, "participants": list(range(7))},
        "state_count": len(state_values),
        "edge_count": len(edges),
        "initial_state_count": len(initial),
        "generator_transpositions": proofs,
        "generator_count": len(proofs),
        "generated_group": "all_7_factorial_participant_permutations",
        "all_generator_automorphisms_pass": True,
        "bounded_participant_permutation_robustness": "pass",
        "unbounded_or_cross_scope_robustness": None,
    }


def build(*, image: str, timeout_seconds: int) -> dict[str, Any]:
    source = committed(SOURCE)
    committed(CONFIG)
    committed(MANIFEST)
    committed(CONTRACT)
    committed(IDENTITY)
    identity = json.loads(IDENTITY.read_text(encoding="utf-8"))
    candidate = exact_candidate(source, identity)
    configured = parse_config(CONFIG)
    source_text = source.decode("utf-8")
    fair_definition = "Spec == Init /\\ [][Next]_vars /\\ WF_vars(DetectTermination)"
    if source_text.count(fair_definition) != 1:
        raise ValueError("source fairness definition changed")
    specification_operators = re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\s*==.*\[\]\[", source_text)
    if specification_operators != ["Spec"]:
        raise ValueError("unexpected source-defined behavior specifications")
    image_id, jar = validate_image(image)

    with tempfile.TemporaryDirectory(prefix="tlabench-sync-termination-audit-") as raw:
        base = Path(raw)
        source_work = base / "source"
        candidate_work = base / "candidate"
        shutil.copytree(UPSTREAM, source_work)
        shutil.copytree(UPSTREAM, candidate_work)
        (candidate_work / SOURCE.name).unlink()
        (candidate_work / "Solution.tla").write_bytes(candidate)
        source_result, source_graph = run_tlc(
            source_work, module="SyncTerminationDetection", image_id=image_id, timeout_seconds=timeout_seconds
        )
        candidate_result, candidate_graph = run_tlc(
            candidate_work, module="Solution", image_id=image_id, timeout_seconds=timeout_seconds
        )
    if source_result != candidate_result:
        raise ValueError("source and exact candidate configured results differ")
    if graph_signature(source_graph) != graph_signature(candidate_graph):
        raise ValueError("source and exact candidate projected graphs differ")
    for invariant in configured["invariants"]:
        if candidate_result["configured_invariant_coverage"].get(invariant, 0) <= 0:
            raise ValueError(f"configured invariant was not evaluated: {invariant}")
    robustness = prove_participant_permutations(candidate_graph)

    return {
        "schema_version": "1.0",
        "artifact_kind": "exact_candidate_configured_property_and_robustness_audit",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": TASK_ID,
        "generation": {
            "generator": reference(SCRIPT),
            "source_or_config_modified": False,
            "candidate_change": "module_header_SyncTerminationDetection_to_Solution_only",
            "transitions_predicates_or_scopes_invented": False,
            "derived_unfair_config_created": False,
            "full_graph_persisted": False,
            "fail_closed": True,
        },
        "inputs": {
            "source": reference(SOURCE),
            "config": {**reference(CONFIG), "bytes_unchanged": True},
            "manifest": reference(MANIFEST),
            "semantic_contract": reference(CONTRACT),
            "exact_identity": reference(IDENTITY),
            "candidate_sha256": sha256_bytes(candidate),
            "configured": configured,
        },
        "execution": {
            "docker_image_id": image_id,
            "network": "none",
            "workers": 1,
            "cpus": 8,
            "memory_gib": 16,
            "max_heap_gib": 12,
            "timeout_seconds_per_run": timeout_seconds,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION,
            "tla_tools_sha256": jar,
        },
        "configured_candidate": {
            "source": source_result,
            "candidate": candidate_result,
            "source_candidate_result_match": True,
            "source_candidate_projected_graph_match": True,
            "safety_gate": "pass",
            "liveness_under_configured_fairness_gate": "pass",
            "configured_fairness": "WF_vars(DetectTermination)",
        },
        "fairness_discrimination": {
            "state": "unsupported",
            "reason": (
                "the only pinned config selects the fair Spec, and the source defines no unfair "
                "behavior specification or designated unfair/faulty case"
            ),
            "source_defined_behavior_specifications": specification_operators,
            "unfair_candidate_run_performed": False,
            "invented_unfair_predicate_or_config": False,
            "calibration_fairness_discrimination_gate": "not_satisfied",
        },
        "participant_permutation_robustness": robustness,
        "calibration_support": {
            "configured_safety": "pass",
            "configured_liveness_under_source_fairness": "pass",
            "fairness_discrimination": "unsupported",
            "bounded_participant_permutation_robustness": "pass",
            "accepted_calibration_eligible_from_this_report_alone": False,
        },
        "claims": {
            "both_configured_runs_exhausted": True,
            "source_candidate_configured_results_match": True,
            "bounded_N7_participant_permutation_automorphism": True,
            "unbounded_or_cross_scope_robustness": False,
            "fairness_discrimination_proved": False,
            "official_benchmark_pass": None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--image", default=PINNED_IMAGE_ID)
    parser.add_argument("--timeout-seconds", type=int, default=600)
    args = parser.parse_args()
    payload = build(image=args.image, timeout_seconds=args.timeout_seconds)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
