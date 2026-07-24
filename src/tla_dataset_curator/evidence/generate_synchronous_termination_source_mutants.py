#!/usr/bin/env python3
"""Generate machine-distinguished one-token mutants of the pinned sync model."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from tla_agent_bench.task_eval import (  # noqa: E402
    TLAPLUS_TOOLS_SHA256,
    TLAPLUS_TOOLS_VERSION,
)
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.projected_trace_basis import parse_dot_graph, project_graph  # noqa: E402


TASK_ID = "synchronous-termination-abstraction"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/specifications/ewd840/SyncTerminationDetection.tla"
CONFIG = PACKAGE / "upstream/specifications/ewd840/SyncTerminationDetection.cfg"
CONTRACT = PACKAGE / "analysis/semantic-validation/contract.yaml"
OUTPUT = PACKAGE / "source-mutant-suite.json"
PINNED_IMAGE_ID = "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"
SEED = 20260722
FP_INDEX = 0
WORKERS = 1
TIMEOUT_SECONDS = 120
MAX_GRAPH_BYTES = 32 * 1024 * 1024
STATES = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue")
DEPTH = re.compile(r"depth of the complete state graph search is (\d+)")


@dataclass(frozen=True)
class Mutation:
    mutation_id: str
    mutation_type: str
    anchor: str
    token: str
    replacement: str
    token_occurrence: int = 1


MUTATIONS = (
    Mutation("node-lower-0-to-1", "domain_literal", "Node == 0 .. N-1", "0", "1"),
    Mutation("node-upper-1-to-0", "domain_literal", "Node == 0 .. N-1", "1", "0"),
    Mutation("node-upper-1-to-2", "domain_literal", "Node == 0 .. N-1", "1", "2"),
    Mutation("init-false-to-true", "boolean_literal", "terminationDetected \\in {FALSE, terminated}", "FALSE", "TRUE"),
    Mutation("init-terminated-to-true", "identifier_to_boolean", "terminationDetected \\in {FALSE, terminated}", "terminated", "TRUE"),
    Mutation("init-terminated-to-false", "identifier_to_boolean", "terminationDetected \\in {FALSE, terminated}", "terminated", "FALSE"),
    Mutation("terminate-guard-i-to-0", "index_token", "Terminate(i) ==  \\* node i terminates\n  /\\ active[i]", "i", "0", 3),
    Mutation("terminate-update-i-to-0", "index_token", "active' = [active EXCEPT ![i] = FALSE]", "i", "0"),
    Mutation("terminate-false-to-true", "boolean_literal", "active' = [active EXCEPT ![i] = FALSE]", "FALSE", "TRUE"),
    Mutation("terminate-choice-predicate-to-next-flag", "identifier_token", "{terminationDetected, terminated'}", "terminated", "terminationDetected"),
    Mutation("wakeup-guard-i-to-j", "index_token", "Wakeup(i,j) ==  \\* node i activates node j\n  /\\ active[i]", "i", "j", 3),
    Mutation("wakeup-update-j-to-i", "index_token", "active' = [active EXCEPT ![j] = TRUE]", "j", "i"),
    Mutation("wakeup-true-to-false", "boolean_literal", "active' = [active EXCEPT ![j] = TRUE]", "TRUE", "FALSE"),
    Mutation("detect-guard-to-flag", "identifier_token", "DetectTermination ==\n  /\\ terminated", "terminated", "terminationDetected"),
    Mutation("detect-true-to-false", "boolean_literal", "terminationDetected' = TRUE", "TRUE", "FALSE"),
    Mutation("next-terminate-i-to-0", "argument_token", "\\E i \\in Node : Terminate(i)", "i", "0", 2),
    Mutation("next-wakeup-i-to-j", "argument_token", "\\E i,j \\in Node : Wakeup(i,j)", "i", "j", 2),
    Mutation("next-wakeup-j-to-i", "argument_token", "\\E i,j \\in Node : Wakeup(i,j)", "j", "i", 2),
    Mutation("next-terminate-exists-to-forall", "quantifier_token", "\\E i \\in Node : Terminate(i)", "\\E", "\\A"),
    Mutation("next-wakeup-exists-to-forall", "quantifier_token", "\\E i,j \\in Node : Wakeup(i,j)", "\\E", "\\A"),
    Mutation("next-terminate-or-to-and", "boolean_connective", "  \\/ \\E i \\in Node : Terminate(i)", "\\/", "/\\"),
    Mutation("next-wakeup-or-to-and", "boolean_connective", "  \\/ \\E i,j \\in Node : Wakeup(i,j)", "\\/", "/\\"),
    Mutation("next-detect-or-to-and", "boolean_connective", "  \\/ DetectTermination", "\\/", "/\\"),
    Mutation("fairness-weak-to-strong", "fairness_token", "WF_vars(DetectTermination)", "WF_vars", "SF_vars"),
)


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def committed(path: Path) -> bytes:
    relative = path.relative_to(ROOT).as_posix()
    value = subprocess.run(
        ["git", "show", f"HEAD:{relative}"], cwd=ROOT, check=True, capture_output=True
    ).stdout
    if not path.is_file() or path.read_bytes() != value:
        raise ValueError(f"committed input has worktree drift: {relative}")
    return value


def mutation_offset(source: str, mutation: Mutation) -> int:
    if source.count(mutation.anchor) != 1:
        raise ValueError(f"{mutation.mutation_id}: mutation anchor is not unique")
    anchor_start = source.index(mutation.anchor)
    offsets = [
        match.start()
        for match in re.finditer(re.escape(mutation.token), mutation.anchor)
    ]
    if len(offsets) < mutation.token_occurrence:
        raise ValueError(f"{mutation.mutation_id}: token occurrence is absent")
    return anchor_start + offsets[mutation.token_occurrence - 1]


def apply_mutation(source: str, mutation: Mutation) -> tuple[str, int]:
    start = mutation_offset(source, mutation)
    end = start + len(mutation.token)
    if source[start:end] != mutation.token:
        raise ValueError(f"{mutation.mutation_id}: token anchor drift")
    return source[:start] + mutation.replacement + source[end:], start


def graph_wrapper() -> str:
    return "\n".join(
        (
            "---------------- MODULE MutantGraph ----------------",
            "EXTENDS SyncTerminationDetection",
            "TraceInit == Init",
            "TraceNext == Next",
            "ProjectedState == <<active, terminationDetected>>",
            "====================================================",
            "",
        )
    )


def graph_config(config: bytes) -> bytes:
    match = re.search(rb"(?ms)^CONSTANTS\s+N\s*=\s*7\s*$", config)
    if match is None:
        raise ValueError("pinned config no longer contains the exact N=7 assignment")
    return match.group(0) + b"\nINIT TraceInit\nNEXT TraceNext\nCHECK_DEADLOCK FALSE\n"


def docker_run(work: Path, args: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    cidfile = work / "container.cid"
    command = [
        "docker", "run", "--rm", "--cidfile", str(cidfile), "--network", "none",
        "--cpus", "8", "--memory", "16g", "--entrypoint", "java",
        "-v", f"{work}:/work", "-w", "/work", PINNED_IMAGE_ID,
        "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", str(WORKERS),
        "-fp", str(FP_INDEX), "-seed", str(SEED), *args,
    ]
    try:
        return subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        if cidfile.is_file():
            subprocess.run(
                ["docker", "rm", "-f", cidfile.read_text().strip()], capture_output=True
            )
        raise ValueError("TLC execution timed out") from error


def run_graph(source: str, config: bytes) -> tuple[dict[str, Any], dict[str, int]]:
    with tempfile.TemporaryDirectory(prefix="sync-termination-mutant-graph-") as raw:
        work = Path(raw)
        (work / "SyncTerminationDetection.tla").write_text(source, encoding="utf-8")
        (work / "MutantGraph.tla").write_text(graph_wrapper(), encoding="utf-8")
        (work / "MutantGraph.cfg").write_bytes(graph_config(config))
        process = docker_run(
            work,
            ["-deadlock", "-config", "MutantGraph.cfg", "-dump", "dot,actionlabels", "graph.dot", "MutantGraph"],
            TIMEOUT_SECONDS,
        )
        output = process.stdout + "\n" + process.stderr
        if process.returncode != 0:
            raise ValueError(f"graph TLC failed with exit {process.returncode}")
        counts, depth = STATES.search(output), DEPTH.search(output)
        if counts is None or depth is None:
            raise ValueError("graph TLC did not report exhaustive completion")
        generated, distinct = map(int, counts.groups())
        dot = work / "graph.dot"
        if not dot.is_file() or dot.stat().st_size > MAX_GRAPH_BYTES:
            raise ValueError("graph dump is absent or too large")
        parsed = parse_dot_graph(dot.read_text(encoding="utf-8"))
        if len(parsed.states) != distinct:
            raise ValueError("graph node count differs from TLC output")
        return project_graph(parsed, ["active", "terminationDetected"]), {
            "states_generated": generated,
            "distinct_states": distinct,
            "search_depth": int(depth.group(1)),
        }


def run_upstream_config(source: str, config: bytes) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="sync-termination-mutant-config-") as raw:
        work = Path(raw)
        (work / "SyncTerminationDetection.tla").write_text(source, encoding="utf-8")
        (work / "SyncTerminationDetection.cfg").write_bytes(config)
        process = docker_run(
            work,
            ["-config", "SyncTerminationDetection.cfg", "SyncTerminationDetection"],
            TIMEOUT_SECONDS,
        )
        output = process.stdout + "\n" + process.stderr
        result: dict[str, Any] = {"exit_code": process.returncode}
        if process.returncode == 0:
            match, depth = STATES.search(output), DEPTH.search(output)
            if match is None or depth is None:
                raise ValueError("unchanged-config TLC did not report completion")
            result.update(
                {
                    "verdict": "pass_exhausted",
                    "states_generated": int(match.group(1)),
                    "distinct_states": int(match.group(2)),
                    "search_depth": int(depth.group(1)),
                }
            )
        elif process.returncode == 12 and "Invariant" in output:
            result["verdict"] = "invariant_counterexample"
        elif process.returncode == 13 and "Temporal properties were violated" in output:
            result["verdict"] = "temporal_counterexample"
        else:
            raise ValueError(f"unchanged-config TLC failed without a supported witness (exit {process.returncode})")
        return result


def graph_parts(graph: dict[str, Any]) -> tuple[list[str], set[tuple[str, str, str]], dict[str, Any]]:
    return (
        list(graph["initial_state_ids"]),
        {(item["from_state_id"], item["action"], item["to_state_id"]) for item in graph["edges"]},
        {item["state_id"]: item["values"] for item in graph["states"]},
    )


def shortest_path(initial: list[str], edges: set[tuple[str, str, str]], target: str) -> list[tuple[str, str, str]]:
    outgoing: dict[str, list[tuple[str, str, str]]] = {}
    for edge in edges:
        outgoing.setdefault(edge[0], []).append(edge)
    queue = deque(sorted(initial))
    previous: dict[str, tuple[str, str, str] | None] = {state: None for state in initial}
    while queue:
        current = queue.popleft()
        if current == target:
            path = []
            while previous[current] is not None:
                edge = previous[current]
                assert edge is not None
                path.append(edge)
                current = edge[0]
            return list(reversed(path))
        for edge in sorted(outgoing.get(current, []), key=lambda item: (item[1], item[2])):
            if edge[2] not in previous:
                previous[edge[2]] = edge
                queue.append(edge[2])
    raise ValueError("difference source is not reachable")


def distinguish(exact: dict[str, Any], mutant: dict[str, Any]) -> dict[str, Any] | None:
    exact_initial, exact_edges, exact_states = graph_parts(exact)
    mutant_initial, mutant_edges, mutant_states = graph_parts(mutant)
    for direction, difference, initial, edges, states in (
        ("mutant_accepts_upstream_invalid_edge", mutant_edges - exact_edges, mutant_initial, mutant_edges, mutant_states),
        ("mutant_rejects_upstream_valid_edge", exact_edges - mutant_edges, exact_initial, exact_edges, exact_states),
    ):
        for edge in sorted(difference):
            try:
                prefix = shortest_path(initial, edges, edge[0])
            except ValueError:
                continue
            trace = [*prefix, edge]
            return {
                "direction": direction,
                "trace": {
                    "initial_state_id": trace[0][0],
                    "steps": [
                        {"from_state_id": source, "action": action, "to_state_id": target, "post": states[target]}
                        for source, action, target in trace
                    ],
                },
                "designated_difference": {
                    "kind": "edge",
                    "from_state_id": edge[0],
                    "action": edge[1],
                    "to_state_id": edge[2],
                    "step_index": len(trace) - 1,
                    "present_in_exact": edge in exact_edges,
                    "present_in_mutant": edge in mutant_edges,
                },
            }
    return None


def build(count: int = 12) -> dict[str, Any]:
    source_bytes, config_bytes, contract_bytes = committed(SOURCE), committed(CONFIG), committed(CONTRACT)
    source = source_bytes.decode("utf-8")
    contract = yaml.safe_load(contract_bytes)
    if contract.get("upstream_module") != "SyncTerminationDetection" or contract.get("variables") != ["active", "terminationDetected"]:
        raise ValueError("semantic contract no longer matches the audited source surface")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum", PINNED_IMAGE_ID, "/opt/tla/tla2tools.jar"],
        check=True, text=True, capture_output=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("pinned image has the wrong TLA+ Tools JAR")

    retained, rejected = [], []
    with exclusive_host_probe_lock():
        exact_graph, exact_execution = run_graph(source, config_bytes)
        for mutation in MUTATIONS:
            mutated, start = apply_mutation(source, mutation)
            try:
                graph, execution = run_graph(mutated, config_bytes)
                witness = distinguish(exact_graph, graph)
                if witness is None:
                    raise ValueError("mutant projected graph has no reachable edge difference")
                config_result = run_upstream_config(mutated, config_bytes)
            except ValueError as error:
                rejected.append({"mutation_id": mutation.mutation_id, "reason": str(error)})
                continue
            retained.append(
                {
                    "mutant_id": f"mutant-{len(retained) + 1:03d}",
                    "mutation": {
                        "mutation_id": mutation.mutation_id,
                        "type": mutation.mutation_type,
                        "source_line": source.count("\n", 0, start) + 1,
                        "original_token": mutation.token,
                        "replacement_token": mutation.replacement,
                        "mutated_source_sha256": sha256(mutated.encode()),
                    },
                    "graph_execution": execution,
                    "unchanged_upstream_config_execution": config_result,
                    "distinguishing_witness": witness,
                }
            )
            if len(retained) == count:
                break
    if len(retained) != count:
        raise ValueError(f"retained only {len(retained)} of {count} required mutants")
    return {
        "schema_version": "1.0",
        "artifact_kind": "source_derived_projected_mutant_suite",
        "task_id": TASK_ID,
        "diagnostic_only": True,
        "official_pass": None,
        "generation": {
            "method": "deterministic_one_token_mutation_of_pinned_protocol_source",
            "wrapper_order": "audited_source_anchor_order",
            "requested_retained_mutants": count,
            "retained_mutants": len(retained),
            "rejected_before_target": rejected,
            "mutated_sources_persisted": False,
            "invented_protocol_semantics": False,
            "invented_finite_scope": False,
        },
        "finite_scope": {
            "upstream_config_path": CONFIG.relative_to(ROOT).as_posix(),
            "upstream_config_sha256": sha256(config_bytes),
            "constant_assignment": "N = 7",
            "unchanged": True,
        },
        "exact_graph_execution": exact_execution,
        "determinism": {"seed": SEED, "fingerprint_polynomial_index": FP_INDEX, "workers": WORKERS},
        "limits": {"network": "none", "cpu_limit": 8, "memory_gib": 16, "per_run_timeout_seconds": TIMEOUT_SECONDS, "fail_closed": True},
        "provenance": {
            "source_path": SOURCE.relative_to(ROOT).as_posix(),
            "source_sha256": sha256(source_bytes),
            "semantic_contract_path": CONTRACT.relative_to(ROOT).as_posix(),
            "semantic_contract_sha256": sha256(contract_bytes),
            "generator_path": Path(__file__).relative_to(ROOT).as_posix(),
            "generator_sha256": sha256(Path(__file__).read_bytes()),
            "docker_image_id": PINNED_IMAGE_ID,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION,
            "tla_tools_sha256": jar,
        },
        "mutants": retained,
        "claims": {
            "all_retained_mutants_have_machine_generated_edge_witnesses": True,
            "all_retained_mutants_ran_under_unchanged_upstream_config": True,
            "all_retained_mutants_non_equivalent_in_bounded_projection": True,
            "unbounded_non_equivalence": False,
            "official_benchmark_pass": None,
        },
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
            raise SystemExit(f"stale mutant suite: {OUTPUT.relative_to(ROOT)}")
        return 0
    OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
