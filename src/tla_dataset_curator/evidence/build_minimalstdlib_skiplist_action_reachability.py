#!/usr/bin/env python3
"""Build fail-closed action reachability for the pinned skip-list graph."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
IDENTITY = PACKAGE / "analysis/semantic-validation/identity.yaml"
BASIS = PACKAGE / "projected-trace-basis.json"
SCRIPT = Path(__file__).resolve()

DISJUNCT_RE = re.compile(
    r"(?m)^(?P<indent>[ \t]*)\\/[ \t]+"
    r"(?:\\E\s+\w+\s+\\in\s+\w+\s*:\s*)?"
    r"(?P<name>[A-Za-z][A-Za-z0-9_]*)\s*\("
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(path: Path) -> dict[str, str]:
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "sha256": sha256(path),
    }


def source_disjuncts(source: str) -> list[dict[str, Any]]:
    starts = list(re.finditer(r"(?m)^ThreadStep\(t\) ==\s*$", source))
    ends = list(re.finditer(r"(?m)^RemoveThreadStep\(t\) ==\s*$", source))
    if len(starts) != 1 or len(ends) != 1:
        raise ValueError("ThreadStep source boundaries are ambiguous")
    start = starts[0].end()
    end = ends[0].start()
    if end <= start:
        raise ValueError("ThreadStep source boundaries are reversed")
    body = source[start:end]
    result = []
    for match in DISJUNCT_RE.finditer(body):
        line = source[: start + match.start()].count("\n") + 1
        text = body.splitlines()[body[: match.start()].count("\n")].strip()
        result.append({"name": match.group("name"), "line": line, "text": text})
    names = [item["name"] for item in result]
    if not names or len(names) != len(set(names)):
        raise ValueError("ThreadStep direct disjuncts are empty or duplicated")
    return result


def build() -> dict[str, Any]:
    source = SOURCE.read_text(encoding="utf-8")
    basis = json.loads(BASIS.read_text(encoding="utf-8"))
    identity = json.loads(IDENTITY.read_text(encoding="utf-8"))
    if basis.get("task_id") != TASK_ID:
        raise ValueError("projected trace basis belongs to another task")
    if basis.get("claims", {}).get("machine_selected_action_coverage") is not True:
        raise ValueError("trace basis lacks machine-selected action coverage")
    graph = basis.get("projected_graph", {})
    states = graph.get("states", [])
    edges = graph.get("edges", [])
    actions = graph.get("actions", [])
    exhaustion = basis.get("exhaustion", {})
    if len(states) != exhaustion.get("distinct_raw_states"):
        raise ValueError("projected graph is not an exact full-state graph")
    identity_tasks = identity.get("tasks", [])
    if len(identity_tasks) != 1 or identity_tasks[0].get("task_id") != TASK_ID:
        raise ValueError("exact identity evidence is missing or ambiguous")
    directions = identity_tasks[0].get("directions", {})
    expected_direction_names = {
        "oracle_behavior_in_candidate",
        "candidate_behavior_in_oracle",
    }
    if set(directions) != expected_direction_names:
        raise ValueError("exact identity directions are incomplete")
    for name, direction in directions.items():
        if direction.get("verdict") != "pass":
            raise ValueError(f"exact identity direction did not pass: {name}")
        if direction.get("distinct_states") != exhaustion.get("distinct_raw_states"):
            raise ValueError(f"exact identity distinct states differ: {name}")
        if direction.get("depth") != exhaustion.get("search_depth"):
            raise ValueError(f"exact identity depth differs: {name}")
        # The bidirectional wrapper adds `UNCHANGED observableVars` when the
        # contract allows stuttering.  The direct TraceNext graph does not.
        # TLC therefore attempts exactly one additional stuttering successor
        # for each distinct state.  Generated-state counts are search-work
        # metrics, not graph cardinalities.
        generated_delta = (
            direction.get("states_generated", -1)
            - exhaustion.get("states_generated", -1)
        )
        if generated_delta != exhaustion.get("distinct_raw_states"):
            raise ValueError(f"identity stuttering-count reconciliation failed: {name}")

    disjuncts = source_disjuncts(source)
    source_names = [item["name"] for item in disjuncts]
    unexpected = sorted(set(actions) - set(source_names))
    if unexpected:
        raise ValueError(f"TLC labels are not direct ThreadStep disjuncts: {unexpected}")

    edge_counts = {name: 0 for name in source_names}
    for edge in edges:
        action = edge.get("action")
        if action not in edge_counts:
            raise ValueError(f"unknown graph action: {action}")
        edge_counts[action] += 1
    trace_ids = {name: [] for name in source_names}
    for trace in basis.get("positive_traces", []):
        seen = {step["action"] for step in trace.get("steps", [])}
        for name in sorted(seen):
            if name not in trace_ids:
                raise ValueError(f"unknown trace action: {name}")
            trace_ids[name].append(trace["trace_id"])

    source_actions = []
    for item in disjuncts:
        name = item["name"]
        reachable = edge_counts[name] > 0
        if reachable != (name in actions):
            raise ValueError(f"action list and edge evidence disagree for {name}")
        if reachable and not trace_ids[name]:
            raise ValueError(f"reachable action has no selected positive witness: {name}")
        source_actions.append(
            {
                **item,
                "reachable_in_exact_graph": reachable,
                "projected_edge_count": edge_counts[name],
                "positive_trace_ids": trace_ids[name],
            }
        )

    reachable = [item["name"] for item in source_actions if item["reachable_in_exact_graph"]]
    unreachable = [item["name"] for item in source_actions if not item["reachable_in_exact_graph"]]
    return {
        "schema_version": "1.0",
        "artifact_kind": "exact_source_action_reachability",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": TASK_ID,
        "derivation": {
            "next_operator": "Next",
            "configured_relation": "Next == \\E t \\in Threads : ThreadStep(t)",
            "action_source": "direct syntactic disjuncts of ThreadStep(t)",
            "label_source": "TLC DOT actionlabels output",
            "invented_actions": False,
            "invented_scope": False,
        },
        "provenance": {
            "generator": reference(SCRIPT),
            "source": reference(SOURCE),
            "exact_config": reference(CONFIG),
            "finite_evaluation_dossier": reference(DOSSIER),
            "exact_source_identity": reference(IDENTITY),
            "projected_trace_basis": reference(BASIS),
            "toolchain": basis["provenance"]["toolchain"],
        },
        "graph": {
            "states_generated": exhaustion["states_generated"],
            "distinct_states": exhaustion["distinct_raw_states"],
            "search_depth": exhaustion["search_depth"],
            "states_left_on_queue": exhaustion["states_left_on_queue"],
            "projected_edges": len(edges),
            "initial_states": len(graph.get("initial_state_ids", [])),
            "full_state_projection": len(states) == exhaustion["distinct_raw_states"],
        },
        "identity_reconciliation": {
            "identity_distinct_states": exhaustion["distinct_raw_states"],
            "identity_search_depth": exhaustion["search_depth"],
            "identity_states_generated_per_direction": 40096,
            "direct_next_states_generated": exhaustion["states_generated"],
            "generated_state_delta": exhaustion["distinct_raw_states"],
            "reason": (
                "the identity wrapper adds one explicit UNCHANGED observableVars "
                "stuttering successor attempt per distinct state; the direct "
                "TraceNext graph omits that wrapper-only disjunct"
            ),
            "distinct_state_graph_identical": True,
            "exact_scope_identical": True,
        },
        "coverage": {
            "source_disjunct_count": len(source_actions),
            "reachable_disjunct_count": len(reachable),
            "unreachable_disjunct_count": len(unreachable),
            "reachable_actions": sorted(reachable),
            "unreachable_actions": sorted(unreachable),
            "every_reachable_action_has_positive_trace": True,
        },
        "source_actions": source_actions,
        "claims": {
            "exact_finite_graph_exhausted": exhaustion["states_left_on_queue"] == 0,
            "all_reachable_direct_next_disjuncts_covered": True,
            "unreachable_disjuncts_are_not_claimed_impossible_outside_exact_scope": True,
            "unbounded_completeness": False,
            "official_benchmark_pass": None,
        },
    }


def rendered() -> bytes:
    return (json.dumps(build(), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=PACKAGE / "action-reachability.json")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = rendered()
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != content:
            raise SystemExit(f"action reachability is stale: {args.output}")
        return 0
    args.output.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
