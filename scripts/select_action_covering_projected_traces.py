#!/usr/bin/env python3
"""Select deterministic action-covering traces from an exact projected graph."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import deque
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path(__file__).resolve()


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def step_signature(steps: list[dict[str, Any]]) -> str:
    return json.dumps(steps, sort_keys=True, separators=(",", ":"))


def select(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("artifact_kind") != "bounded_projected_trace_basis":
        raise ValueError("input is not a projected trace basis")
    exhaustion = payload.get("exhaustion", {})
    graph = payload.get("projected_graph", {})
    states = graph.get("states")
    edges = graph.get("edges")
    initials = graph.get("initial_state_ids")
    actions = graph.get("actions")
    if not all(isinstance(value, list) for value in (states, edges, initials, actions)):
        raise ValueError("projected graph is incomplete")
    if len(states) != exhaustion.get("distinct_raw_states"):
        raise ValueError(
            "action-covering selection requires an exact full-state projection"
        )
    requested = payload.get("limits", {}).get("requested_positive_traces")
    max_depth = payload.get("limits", {}).get("max_trace_depth")
    if not isinstance(requested, int) or requested < len(actions):
        raise ValueError("requested trace count cannot cover every action")
    if not isinstance(max_depth, int) or max_depth < 1:
        raise ValueError("max trace depth is invalid")

    values = {item["state_id"]: item["values"] for item in states}
    outgoing: dict[str, list[dict[str, str]]] = {state_id: [] for state_id in values}
    for edge in edges:
        source = edge.get("from_state_id")
        target = edge.get("to_state_id")
        action = edge.get("action")
        if source not in outgoing or target not in values or action not in actions:
            raise ValueError("projected edge refers to unknown graph data")
        outgoing[source].append(edge)
    for state_edges in outgoing.values():
        state_edges.sort(key=lambda item: (item["action"], item["to_state_id"]))

    predecessor: dict[str, tuple[str, str] | None] = {}
    queue: deque[str] = deque()
    for state_id in sorted(initials):
        if state_id not in values:
            raise ValueError("initial state is absent from projected states")
        predecessor[state_id] = None
        queue.append(state_id)
    while queue:
        source = queue.popleft()
        for edge in outgoing[source]:
            target = edge["to_state_id"]
            if target not in predecessor:
                predecessor[target] = (source, edge["action"])
                queue.append(target)

    def path_to(state_id: str) -> list[tuple[str, str, str]]:
        reverse: list[tuple[str, str, str]] = []
        current = state_id
        while predecessor[current] is not None:
            source, action = predecessor[current]
            reverse.append((source, action, current))
            current = source
        return list(reversed(reverse))

    def render(path: list[tuple[str, str, str]]) -> dict[str, Any]:
        initial = path[0][0]
        return {
            "initial_state_id": initial,
            "steps": [
                {
                    "action": action,
                    "from_state_id": source,
                    "to_state_id": target,
                    "post": values[target],
                }
                for source, action, target in path
            ],
        }

    witnesses: list[dict[str, Any]] = []
    for action in sorted(actions):
        candidates: list[tuple[int, str, dict[str, Any]]] = []
        for edge in edges:
            if edge["action"] != action or edge["from_state_id"] not in predecessor:
                continue
            path = [
                *path_to(edge["from_state_id"]),
                (edge["from_state_id"], action, edge["to_state_id"]),
            ]
            if len(path) > max_depth:
                continue
            trace = render(path)
            candidates.append((len(path), step_signature(trace["steps"]), trace))
        if not candidates:
            raise ValueError(f"no bounded reachable witness for action: {action}")
        witnesses.append(min(candidates, key=lambda item: (item[0], item[1]))[2])

    selected: list[dict[str, Any]] = []
    signatures: set[str] = set()
    for trace in [*witnesses, *payload.get("positive_traces", [])]:
        signature = step_signature(trace["steps"])
        if signature in signatures:
            continue
        signatures.add(signature)
        selected.append(
            {
                "trace_id": f"positive-{len(selected) + 1:03d}",
                "initial_state_id": trace["initial_state_id"],
                "steps": trace["steps"],
            }
        )
        if len(selected) == requested:
            break
    if len(selected) != requested:
        raise ValueError("action witnesses and extracted traces do not fill trace basis")
    covered = sorted(
        {step["action"] for trace in selected for step in trace["steps"]}
    )
    if covered != sorted(actions):
        raise ValueError("selected traces do not cover every projected action")

    payload["positive_traces"] = selected
    payload["trace_shortfall"] = 0
    payload["provenance"]["trace_selection"] = {
        "path": SCRIPT.relative_to(ROOT).as_posix(),
        "sha256": sha256(SCRIPT.read_bytes()),
        "policy": "shortest_reachable_witness_per_action_then_extracted_fill",
        "requires_full_state_projection": True,
    }
    payload["positive_trace_coverage"] = {
        "all_projected_actions_covered": True,
        "actions": covered,
        "action_count": len(covered),
        "trace_count": len(selected),
        "maximum_selected_depth": max(len(trace["steps"]) for trace in selected),
    }
    payload["claims"]["machine_selected_action_coverage"] = True
    return payload


def render(path: Path) -> bytes:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return (json.dumps(select(payload), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = render(args.path)
    if args.check:
        if args.path.read_bytes() != output:
            raise SystemExit(f"action-covering traces are stale: {args.path}")
        return 0
    args.path.write_bytes(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
