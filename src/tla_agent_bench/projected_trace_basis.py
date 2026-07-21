from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from dataclasses import dataclass
from typing import Any


NODE_RE = re.compile(r'^(-?\d+) \[label="((?:\\.|[^"\\])*)"(.*?)\];?$')
EDGE_RE = re.compile(
    r'^(-?\d+) -> (-?\d+) \[label="((?:\\.|[^"\\])*)".*\];$'
)
ASSIGNMENT_RE = re.compile(r"(?m)^/\\\s+([A-Za-z][A-Za-z0-9_]*)\s*=\s*")


@dataclass(frozen=True)
class RawEdge:
    source: str
    target: str
    action: str


@dataclass(frozen=True)
class RawGraph:
    states: dict[str, dict[str, str]]
    initial: tuple[str, ...]
    edges: tuple[RawEdge, ...]


def _unescape_dot(value: str) -> str:
    output: list[str] = []
    index = 0
    while index < len(value):
        if value[index] != "\\" or index + 1 >= len(value):
            output.append(value[index])
            index += 1
            continue
        escaped = value[index + 1]
        output.append({"n": "\n", '"': '"', "\\": "\\"}.get(escaped, escaped))
        index += 2
    return "".join(output)


def parse_state_label(label: str) -> dict[str, str]:
    matches = list(ASSIGNMENT_RE.finditer(label))
    if not matches:
        single = re.fullmatch(
            r"\s*([A-Za-z][A-Za-z0-9_]*)\s*=\s*(.*?)\s*",
            label,
            re.DOTALL,
        )
        if single is None or not single.group(2):
            raise ValueError("TLC DOT node has no state assignments")
        return {single.group(1): single.group(2)}
    state: dict[str, str] = {}
    for index, match in enumerate(matches):
        name = match.group(1)
        if name in state:
            raise ValueError(f"duplicate state assignment: {name}")
        end = matches[index + 1].start() if index + 1 < len(matches) else len(label)
        value = label[match.end() : end].strip()
        if not value:
            raise ValueError(f"empty state assignment: {name}")
        state[name] = value
    return state


def parse_dot_graph(content: str) -> RawGraph:
    states: dict[str, dict[str, str]] = {}
    initial: set[str] = set()
    edges: list[RawEdge] = []
    for line in content.splitlines():
        stripped = line.strip()
        node = NODE_RE.match(stripped)
        if node:
            raw_id, raw_label, attributes = node.groups()
            state = parse_state_label(_unescape_dot(raw_label))
            previous = states.get(raw_id)
            if previous is not None and previous != state:
                raise ValueError(f"TLC DOT node {raw_id} has conflicting labels")
            states[raw_id] = state
            if re.search(r"\bstyle\s*=\s*filled\b", attributes):
                initial.add(raw_id)
            continue
        edge = EDGE_RE.match(stripped)
        if edge:
            source, target, raw_action = edge.groups()
            action = _unescape_dot(raw_action).strip()
            if not action:
                raise ValueError("TLC DOT edge has an empty action label")
            edges.append(RawEdge(source, target, action))
    if not states or not initial:
        raise ValueError("TLC DOT graph has no states or initial states")
    for edge in edges:
        if edge.source not in states or edge.target not in states:
            raise ValueError("TLC DOT edge references an unknown state")
    return RawGraph(
        states=states,
        initial=tuple(sorted(initial, key=int)),
        edges=tuple(sorted(set(edges), key=lambda item: (int(item.source), item.action, int(item.target)))),
    )


def projected_id(state: dict[str, str]) -> str:
    encoded = json.dumps(state, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "s-" + hashlib.sha256(encoded).hexdigest()[:20]


def project_graph(graph: RawGraph, variables: list[str]) -> dict[str, Any]:
    if not variables or len(variables) != len(set(variables)):
        raise ValueError("observable variable projection must be nonempty and unique")
    raw_to_projected: dict[str, str] = {}
    projected_states: dict[str, dict[str, str]] = {}
    for raw_id, full_state in graph.states.items():
        missing = [name for name in variables if name not in full_state]
        if missing:
            raise ValueError("TLC state omits observable variables: " + ", ".join(missing))
        state = {name: full_state[name] for name in variables}
        state_id = projected_id(state)
        previous = projected_states.get(state_id)
        if previous is not None and previous != state:
            raise ValueError("projected state identifier collision")
        projected_states[state_id] = state
        raw_to_projected[raw_id] = state_id
    projected_edges = sorted(
        {
            (raw_to_projected[edge.source], edge.action, raw_to_projected[edge.target])
            for edge in graph.edges
        }
    )
    return {
        "states": [
            {"state_id": state_id, "values": projected_states[state_id]}
            for state_id in sorted(projected_states)
        ],
        "initial_state_ids": sorted({raw_to_projected[item] for item in graph.initial}),
        "actions": sorted({edge[1] for edge in projected_edges}),
        "edges": [
            {"from_state_id": source, "action": action, "to_state_id": target}
            for source, action, target in projected_edges
        ],
        "raw_to_projected": raw_to_projected,
    }


def enumerate_positive_traces(
    graph: RawGraph,
    projected: dict[str, Any],
    *,
    count: int,
    max_depth: int,
) -> list[dict[str, Any]]:
    if count < 1 or max_depth < 1:
        raise ValueError("trace count and depth must be positive")
    raw_to_projected = projected["raw_to_projected"]
    values_by_id = {
        item["state_id"]: item["values"] for item in projected["states"]
    }
    outgoing: dict[str, list[RawEdge]] = {state: [] for state in graph.states}
    for edge in graph.edges:
        outgoing[edge.source].append(edge)
    for values in outgoing.values():
        values.sort(key=lambda item: (item.action, int(item.target)))

    queue = deque((initial, tuple()) for initial in graph.initial)
    traces: list[dict[str, Any]] = []
    signatures: set[str] = set()
    while queue and len(traces) < count:
        current, path = queue.popleft()
        if len(path) >= max_depth:
            continue
        for edge in outgoing[current]:
            next_path = (*path, edge)
            projected_steps = [
                {
                    "action": item.action,
                    "from_state_id": raw_to_projected[item.source],
                    "to_state_id": raw_to_projected[item.target],
                    "post": values_by_id[raw_to_projected[item.target]],
                }
                for item in next_path
            ]
            signature = json.dumps(projected_steps, sort_keys=True, separators=(",", ":"))
            if signature not in signatures:
                signatures.add(signature)
                traces.append(
                    {
                        "trace_id": f"positive-{len(traces) + 1:03d}",
                        "initial_state_id": raw_to_projected[next_path[0].source],
                        "steps": projected_steps,
                    }
                )
                if len(traces) == count:
                    break
            queue.append((edge.target, next_path))
    return traces
