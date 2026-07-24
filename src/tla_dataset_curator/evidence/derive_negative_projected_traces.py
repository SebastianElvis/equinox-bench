#!/usr/bin/env python3
"""Derive near-miss negative traces from an exhausted exact projected graph."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = Path(__file__).resolve()


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def derive(positive_path: Path) -> dict[str, Any]:
    positive_path = positive_path.resolve()
    positive_path.relative_to(ROOT)
    positive = json.loads(positive_path.read_text(encoding="utf-8"))
    graph = positive.get("projected_graph", {})
    states = graph.get("states", [])
    edges = graph.get("edges", [])
    traces = positive.get("positive_traces", [])
    if (
        positive.get("claims", {}).get("machine_selected_action_coverage") is not True
        or len(states) != positive.get("exhaustion", {}).get("distinct_raw_states")
        or len(traces) < 20
    ):
        raise ValueError("positive basis lacks exact full-state action coverage")
    values = {item["state_id"]: item["values"] for item in states}
    edge_set = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in edges
    }
    negative_traces: list[dict[str, Any]] = []
    for index, trace in enumerate(traces[:20], start=1):
        steps = copy.deepcopy(trace["steps"])
        valid = steps[-1]
        source = valid["from_state_id"]
        action = valid["action"]
        valid_target = valid["to_state_id"]
        valid_values = values[valid_target]
        candidates = []
        for state_id, state_values in values.items():
            if (source, action, state_id) in edge_set:
                continue
            distance = sum(
                state_values.get(name) != value
                for name, value in valid_values.items()
            )
            candidates.append((distance, state_id))
        if not candidates:
            raise ValueError(f"no invalid target is available for action: {action}")
        _, invalid_target = min(candidates)
        invalid_index = len(steps) - 1
        steps[invalid_index]["to_state_id"] = invalid_target
        steps[invalid_index]["post"] = values[invalid_target]
        negative_traces.append(
            {
                "trace_id": f"negative-{index:03d}",
                "initial_state_id": trace["initial_state_id"],
                "steps": steps,
                "expected_rejection": {
                    "step_index": invalid_index,
                    "reason": "projected_transition_absent_from_exhausted_exact_graph",
                    "source_state_id": source,
                    "action": action,
                    "invalid_target_state_id": invalid_target,
                    "valid_target_state_id": valid_target,
                },
            }
        )
    covered = sorted(
        {
            trace["expected_rejection"]["action"]
            for trace in negative_traces
        }
    )
    if covered != sorted(graph.get("actions", [])):
        raise ValueError("negative traces do not distinguish every exact action")
    return {
        "schema_version": "1.0",
        "artifact_kind": "bounded_projected_negative_trace_basis",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": positive["task_id"],
        "derivation": {
            "method": "nearest_absent_target_for_final_exact_transition",
            "requires_full_state_projection": True,
            "changes_protocol_semantics": False,
            "invented_finite_scope": False,
        },
        "provenance": {
            "generator": {
                "path": SCRIPT.relative_to(ROOT).as_posix(),
                "sha256": sha256(SCRIPT.read_bytes()),
            },
            "positive_trace_basis": {
                "path": positive_path.relative_to(ROOT).as_posix(),
                "sha256": sha256(positive_path.read_bytes()),
            },
        },
        "coverage": {
            "all_projected_actions_distinguished": True,
            "actions": covered,
            "action_count": len(covered),
            "trace_count": len(negative_traces),
        },
        "negative_traces": negative_traces,
        "claims": {
            "each_prefix_is_an_exact_graph_path": True,
            "each_designated_step_is_absent_from_exact_graph": True,
            "unbounded_completeness": False,
            "official_benchmark_pass": None,
        },
    }


def rendered(positive_path: Path) -> bytes:
    return (json.dumps(derive(positive_path), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("positive_basis", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = rendered(args.positive_basis)
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != content:
            raise SystemExit(f"negative trace basis is stale: {args.output}")
        return 0
    args.output.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
