#!/usr/bin/env python3
"""Generate source mutants and retain only machine-distinguished finite models."""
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
from tla_agent_bench.projected_trace_basis import (  # noqa: E402
    parse_dot_graph,
    project_graph,
)


SEED = 20260721
FP_INDEX = 0
WORKERS = 1
MAX_GRAPH_BYTES = 32 * 1024 * 1024
PINNED_IMAGE_ID = "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"
STATES_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")


@dataclass(frozen=True)
class Mutation:
    mutation_id: str
    mutation_type: str
    start: int
    original: str
    replacement: str
    line: int
    occurrence: int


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
    if not path.is_file() or path.read_bytes() != result.stdout:
        raise ValueError(f"committed input has worktree drift: {relative}")
    return result.stdout


def enumerate_mutations(source: str) -> list[Mutation]:
    """Enumerate deterministic single-token mutations in translated TLA only."""
    begin_marker = r'\* BEGIN TRANSLATION'
    end_marker = r'\* END TRANSLATION'
    begin = source.find(begin_marker)
    end = source.find(end_marker)
    if begin < 0 or end <= begin:
        raise ValueError("source lacks a complete PlusCal translation region")
    region = source[begin:end]
    wrappers: list[tuple[int, str, str, str]] = []
    rules = (
        ("boolean_literal_flip", re.compile(r"\b(TRUE|FALSE)\b"), None),
        ("strict_boundary", re.compile(r"<="), "<"),
        ("equality_flip", re.compile(r"#"), "="),
        ("increment_delta", re.compile(r"\+\s*1\b"), "+ 2"),
    )
    for mutation_type, pattern, fixed_replacement in rules:
        for match in pattern.finditer(region):
            original = match.group(0)
            replacement = fixed_replacement
            if mutation_type == "boolean_literal_flip":
                replacement = "FALSE" if original == "TRUE" else "TRUE"
            assert replacement is not None
            wrappers.append((begin + match.start(), mutation_type, original, replacement))
    wrappers.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    output: list[Mutation] = []
    counts: dict[str, int] = {}
    for start, mutation_type, original, replacement in wrappers:
        counts[mutation_type] = counts.get(mutation_type, 0) + 1
        output.append(
            Mutation(
                mutation_id=f"{mutation_type}-{counts[mutation_type]:03d}",
                mutation_type=mutation_type,
                start=start,
                original=original,
                replacement=replacement,
                line=source.count("\n", 0, start) + 1,
                occurrence=counts[mutation_type],
            )
        )
    return output


def apply_mutation(source: str, mutation: Mutation) -> str:
    end = mutation.start + len(mutation.original)
    if source[mutation.start:end] != mutation.original:
        raise ValueError("mutation anchor no longer matches source")
    return source[:mutation.start] + mutation.replacement + source[end:]


def wrapper(contract: dict[str, Any]) -> str:
    variables = contract["variables"]
    return "\n".join(
        [
            "---------------- MODULE MutantGraph ----------------",
            f"EXTENDS {contract['upstream_module']}, TLC, Naturals",
            f"TraceInit == {'!'.join(contract['upstream_init_operator_path'])}",
            f"TraceNext == {'!'.join(contract['upstream_next_operator_path'])}",
            f"ProjectedState == <<{', '.join(variables)}>>",
            "====================================================",
            "",
        ]
    )


def shortest_path(
    initial: list[str], edges: set[tuple[str, str, str]], target: str
) -> list[tuple[str, str, str]]:
    outgoing: dict[str, list[tuple[str, str, str]]] = {}
    for edge in edges:
        outgoing.setdefault(edge[0], []).append(edge)
    for values in outgoing.values():
        values.sort(key=lambda item: (item[1], item[2]))
    queue = deque(sorted(initial))
    previous: dict[str, tuple[str, str, str] | None] = {item: None for item in initial}
    while queue:
        current = queue.popleft()
        if current == target:
            path: list[tuple[str, str, str]] = []
            while previous[current] is not None:
                edge = previous[current]
                assert edge is not None
                path.append(edge)
                current = edge[0]
            return list(reversed(path))
        for edge in outgoing.get(current, []):
            if edge[2] not in previous:
                previous[edge[2]] = edge
                queue.append(edge[2])
    raise ValueError("designated edge source is not reachable")


def graph_parts(graph: dict[str, Any]) -> tuple[list[str], set[tuple[str, str, str]], dict[str, Any]]:
    return (
        list(graph["initial_state_ids"]),
        {
            (item["from_state_id"], item["action"], item["to_state_id"])
            for item in graph["edges"]
        },
        {item["state_id"]: item["values"] for item in graph["states"]},
    )


def distinguish(exact: dict[str, Any], mutant: dict[str, Any]) -> dict[str, Any] | None:
    exact_initial, exact_edges, exact_states = graph_parts(exact)
    mutant_initial, mutant_edges, mutant_states = graph_parts(mutant)
    for direction, difference, initial, graph_edges, states in (
        ("mutant_accepts_upstream_invalid_edge", mutant_edges - exact_edges, mutant_initial, mutant_edges, mutant_states),
        ("mutant_rejects_upstream_valid_edge", exact_edges - mutant_edges, exact_initial, exact_edges, exact_states),
    ):
        for edge in sorted(difference, key=lambda item: (item[0], item[1], item[2])):
            try:
                prefix = shortest_path(initial, graph_edges, edge[0])
            except ValueError:
                continue
            full = [*prefix, edge]
            return {
                "direction": direction,
                "trace": {
                    "initial_state_id": full[0][0],
                    "steps": [
                        {
                            "from_state_id": source,
                            "action": action,
                            "to_state_id": target,
                            "post": states[target],
                        }
                        for source, action, target in full
                    ],
                },
                "designated_difference": {
                    "kind": "edge",
                    "from_state_id": edge[0],
                    "action": edge[1],
                    "to_state_id": edge[2],
                    "step_index": len(full) - 1,
                    "present_in_exact": edge in exact_edges,
                    "present_in_mutant": edge in mutant_edges,
                },
            }
    # Initial-state differences are valid non-equivalence evidence, but a retained
    # diagnostic mutant must have a designated reachable edge witness.
    return None


def run_mutant(
    *, source: str, contract: dict[str, Any], config: bytes, image: str, timeout: int
) -> tuple[dict[str, Any], dict[str, int]]:
    with tempfile.TemporaryDirectory(prefix="cactus-mutant-") as raw:
        work = Path(raw)
        (work / f"{contract['upstream_module']}.tla").write_text(source, encoding="utf-8")
        (work / "MutantGraph.tla").write_text(wrapper(contract), encoding="utf-8")
        (work / "MutantGraph.cfg").write_bytes(
            config + (b"\n" if config and not config.endswith(b"\n") else b"")
            + b"INIT TraceInit\nNEXT TraceNext\nCHECK_DEADLOCK FALSE\n"
        )
        cidfile = work / "container.cid"
        command = [
            "docker", "run", "--rm", "--cidfile", str(cidfile), "--network", "none",
            "--cpus", "8", "--memory", "16g", "--entrypoint", "java",
            "-v", f"{work}:/work", "-w", "/work", image,
            "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", str(WORKERS),
            "-fp", str(FP_INDEX), "-seed", str(SEED), "-deadlock", "-config", "MutantGraph.cfg",
            "-dump", "dot,actionlabels,snapshot", "graph.dot", "MutantGraph",
        ]
        try:
            process = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            if cidfile.is_file():
                subprocess.run(["docker", "rm", "-f", cidfile.read_text().strip()], capture_output=True)
            raise ValueError("mutant TLC execution timed out") from error
        combined = process.stdout + "\n" + process.stderr
        if process.returncode != 0:
            # TLC includes wall-clock timestamps and elapsed seconds in its
            # failure output. Do not store that unstable text in the evidence.
            raise ValueError("mutant TLC execution failed")
        counts = STATES_RE.search(combined)
        depth = DEPTH_RE.search(combined)
        if counts is None or depth is None:
            raise ValueError("mutant TLC did not exhaust its graph")
        generated, distinct = map(int, counts.groups())
        graph_path = work / "graph.dot"
        if not graph_path.is_file() or graph_path.stat().st_size > MAX_GRAPH_BYTES:
            raise ValueError("mutant graph is missing or exceeds the size limit")
        graph = parse_dot_graph(graph_path.read_text(encoding="utf-8"))
        if len(graph.states) != distinct:
            raise ValueError("mutant graph node count differs from TLC output")
        projected = project_graph(graph, contract["variables"])
        return projected, {"states_generated": generated, "distinct_states": distinct, "search_depth": int(depth.group(1))}


def generate(task_id: str, *, output: Path, count: int, timeout: int, image: str) -> dict[str, Any]:
    if task_id != "cactus-double-buffer":
        raise ValueError("v1 generator is audited only for cactus-double-buffer")
    package = ROOT / "dataset" / "tasks" / task_id
    contract_bytes = committed(package / "analysis/semantic-validation/contract.yaml")
    contract = yaml.safe_load(contract_bytes)
    source_path = package / "upstream/tla/double_buffer/original/double_buffer.tla"
    source_bytes = committed(source_path)
    source = source_bytes.decode("utf-8")
    config_bytes = committed(package / "analysis/semantic-validation/config.cfg")
    exact_bytes = committed(package / "projected-trace-basis.json")
    exact_payload = json.loads(exact_bytes)
    exact = exact_payload["projected_graph"]
    image_result = subprocess.run(["docker", "image", "inspect", image, "--format", "{{.Id}}"], text=True, capture_output=True, check=True)
    image_id = image_result.stdout.strip()
    if image_id != PINNED_IMAGE_ID:
        raise ValueError("mutant execution image differs from pinned exact-graph image")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum", image, "/opt/tla/tla2tools.jar"],
        text=True, capture_output=True, check=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("mutant image has the wrong TLA+ Tools JAR")
    retained: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    with exclusive_host_probe_lock():
        for mutation in enumerate_mutations(source):
            mutant_source = apply_mutation(source, mutation)
            try:
                graph, execution = run_mutant(
                    source=mutant_source, contract=contract, config=config_bytes, image=image, timeout=timeout
                )
                witness = distinguish(exact, graph)
                if witness is None:
                    raise ValueError("mutant projected graph is equivalent to the exact graph")
            except ValueError as error:
                rejected.append({"mutation_id": mutation.mutation_id, "reason": str(error)})
                continue
            retained.append(
                {
                    "mutant_id": f"mutant-{len(retained) + 1:03d}",
                    "mutation": {
                        "mutation_id": mutation.mutation_id,
                        "type": mutation.mutation_type,
                        "source_line": mutation.line,
                        "occurrence": mutation.occurrence,
                        "original_token": mutation.original,
                        "replacement_token": mutation.replacement,
                        "mutated_source_sha256": sha256(mutant_source.encode("utf-8")),
                    },
                    "execution": execution,
                    "distinguishing_witness": witness,
                }
            )
            if len(retained) == count:
                break
    if len(retained) != count:
        raise ValueError(f"retained only {len(retained)} of {count} required mutants")
    payload = {
        "schema_version": "1.0",
        "artifact_kind": "source_derived_projected_mutant_suite",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": task_id,
        "generation": {
            "method": "deterministic_single_token_mutation_of_pinned_translated_tla",
            "mutation_order": "source_offset_then_operator",
            "requested_retained_mutants": count,
            "retained_mutants": len(retained),
            "rejected_before_target": rejected,
            "mutated_sources_persisted": False,
            "invented_protocol_transitions": False,
            "invented_finite_scope": False,
        },
        "finite_scope": {
            "config_path": "dataset/tasks/cactus-double-buffer/analysis/semantic-validation/config.cfg",
            "config_sha256": sha256(config_bytes),
            "unchanged_from_exact_graph": True,
        },
        "determinism": {"seed": SEED, "fingerprint_polynomial_index": FP_INDEX, "workers": WORKERS},
        "limits": {"per_mutant_timeout_seconds": timeout, "max_graph_bytes": MAX_GRAPH_BYTES, "fail_closed": True},
        "provenance": {
            "source_path": source_path.relative_to(ROOT).as_posix(),
            "source_sha256": sha256(source_bytes),
            "semantic_contract_sha256": sha256(contract_bytes),
            "exact_projected_graph_path": "dataset/tasks/cactus-double-buffer/projected-trace-basis.json",
            "exact_projected_graph_sha256": sha256(exact_bytes),
            "generator_path": "src/tla_dataset_curator/evidence/generate_source_mutant_suite.py",
            "docker_image_id": image_id,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION,
            "tla_tools_sha256": jar,
        },
        "mutants": retained,
        "claims": {
            "all_retained_mutants_exhausted": True,
            "all_retained_mutants_non_equivalent_in_bounded_projection": True,
            "every_designated_difference_machine_checked": True,
            "unbounded_non_equivalence": False,
            "official_benchmark_pass": None,
        },
    }
    destination = output if output.is_absolute() else ROOT / output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task_id")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--image", default=PINNED_IMAGE_ID)
    args = parser.parse_args()
    generate(args.task_id, output=args.output, count=args.count, timeout=args.timeout_seconds, image=args.image)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
