#!/usr/bin/env python3
"""Prove the Cactus slot swap on its committed exact projected graph."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
TASK_ID = "cactus-double-buffer"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
BASIS = PACKAGE / "projected-trace-basis.json"
MANIFEST = PACKAGE / "task.yaml"
SOURCE_MODULE = PACKAGE / "upstream/tla/double_buffer/original/double_buffer.tla"
SOURCE_CONFIG = PACKAGE / "upstream/tla/double_buffer/original/double_buffer.cfg"
OUTPUT = PACKAGE / "robustness-evidence.json"

INDEX_RECORD = re.compile(r"(\bidx \|-> )([12])(?=,)")
INDEX_FIELDS = {"g_idx", "r_current", "r_new_value"}
PLAIN_INDEX_FIELDS = {"kStartingIdx", "w_idx"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def flip_index(value: str) -> str:
    if value == "1":
        return "2"
    if value == "2":
        return "1"
    raise ValueError(f"expected slot index 1 or 2, got {value!r}")


def swap_record_index(value: str) -> str:
    if value == "defaultInitValue":
        return value
    matches = list(INDEX_RECORD.finditer(value))
    if len(matches) != 1:
        raise ValueError(f"expected one slot index in record, got {value!r}")
    return INDEX_RECORD.sub(lambda match: match.group(1) + flip_index(match.group(2)), value)


def split_outer_sequence(value: str) -> tuple[str, str]:
    if not value.startswith("<<") or not value.endswith(">>"):
        raise ValueError(f"expected outer two-item sequence, got {value!r}")
    body = value[2:-2]
    depth = 0
    split_at: int | None = None
    index = 0
    while index < len(body):
        pair = body[index : index + 2]
        if pair == "<<":
            depth += 1
            index += 2
            continue
        if pair == ">>":
            depth -= 1
            if depth < 0:
                raise ValueError(f"unbalanced sequence value: {value!r}")
            index += 2
            continue
        if body[index : index + 2] == ", " and depth == 0:
            if split_at is not None:
                raise ValueError(f"expected exactly two outer items: {value!r}")
            split_at = index
            index += 2
            continue
        index += 1
    if depth != 0 or split_at is None:
        raise ValueError(f"malformed two-item outer sequence: {value!r}")
    left, right = body[:split_at], body[split_at + 2 :]
    if not left or not right:
        raise ValueError(f"empty outer sequence item: {value!r}")
    return left, right


def swap_slots(value: str) -> str:
    left, right = split_outer_sequence(value)
    return f"<<{right}, {left}>>"


def transform_values(values: dict[str, str]) -> dict[str, str]:
    expected_fields = INDEX_FIELDS | PLAIN_INDEX_FIELDS | {"g_slots"}
    missing = expected_fields - values.keys()
    if missing:
        raise ValueError(f"state lacks slot-sensitive fields: {sorted(missing)}")
    transformed = dict(values)
    for name in INDEX_FIELDS:
        transformed[name] = swap_record_index(values[name])
    for name in PLAIN_INDEX_FIELDS:
        value = values[name]
        transformed[name] = value if value == "defaultInitValue" else flip_index(value)
    transformed["g_slots"] = swap_slots(values["g_slots"])
    return transformed


def canonical_values(values: dict[str, str]) -> str:
    return json.dumps(values, sort_keys=True, separators=(",", ":"))


def load_basis(path: Path = BASIS) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("projected trace basis must be a JSON mapping")
    return value


def prove_automorphism(basis: dict[str, Any]) -> dict[str, Any]:
    if basis.get("task_id") != TASK_ID:
        raise ValueError("projected graph has the wrong task id")
    exhaustion = basis.get("exhaustion")
    if not isinstance(exhaustion, dict) or exhaustion.get("states_left_on_queue") != 0:
        raise ValueError("projected graph is not marked exhausted")
    graph = basis.get("projected_graph")
    if not isinstance(graph, dict):
        raise ValueError("projected graph is missing")
    raw_states = graph.get("states")
    raw_edges = graph.get("edges")
    raw_initial = graph.get("initial_state_ids")
    raw_actions = graph.get("actions")
    if not all(isinstance(item, list) for item in (raw_states, raw_edges, raw_initial, raw_actions)):
        raise ValueError("projected graph collections are malformed")
    states: dict[str, dict[str, str]] = {}
    values_to_id: dict[str, str] = {}
    for raw in raw_states:
        if not isinstance(raw, dict):
            raise ValueError("projected state is not a mapping")
        state_id, values = raw.get("state_id"), raw.get("values")
        if not isinstance(state_id, str) or not isinstance(values, dict):
            raise ValueError("projected state lacks id or values")
        if not all(isinstance(key, str) and isinstance(value, str) for key, value in values.items()):
            raise ValueError(f"{state_id}: projected values are not strings")
        key = canonical_values(values)
        if state_id in states or key in values_to_id:
            raise ValueError("projected states contain a duplicate id or value")
        states[state_id] = values
        values_to_id[key] = state_id
    if len(states) != exhaustion.get("distinct_raw_states"):
        raise ValueError("state count differs from exact exhaustion evidence")

    state_map: dict[str, str] = {}
    for state_id, values in states.items():
        transformed = transform_values(values)
        if transform_values(transformed) != values:
            raise ValueError(f"{state_id}: slot transformation is not an involution")
        target = values_to_id.get(canonical_values(transformed))
        if target is None:
            raise ValueError(f"{state_id}: transformed state is absent from exact graph")
        state_map[state_id] = target
    if len(set(state_map.values())) != len(states):
        raise ValueError("slot transformation is not a state bijection")
    if any(state_map.get(target) != source for source, target in state_map.items()):
        raise ValueError("state-id transformation is not an involution")

    edges: set[tuple[str, str, str]] = set()
    for raw in raw_edges:
        if not isinstance(raw, dict):
            raise ValueError("projected edge is not a mapping")
        edge = (raw.get("from_state_id"), raw.get("action"), raw.get("to_state_id"))
        if not all(isinstance(part, str) for part in edge):
            raise ValueError("projected edge is malformed")
        if edge[0] not in states or edge[2] not in states or edge[1] not in raw_actions:
            raise ValueError("projected edge refers to an unknown graph item")
        if edge in edges:
            raise ValueError("projected graph contains duplicate edges")
        edges.add(edge)
    transformed_edges = {(state_map[source], action, state_map[target]) for source, action, target in edges}
    if transformed_edges != edges:
        missing = sorted(transformed_edges - edges)[:1]
        raise ValueError(f"slot swap does not preserve labelled edges: {missing}")

    initial = set(raw_initial)
    if not initial or not initial <= states.keys():
        raise ValueError("initial-state set is empty or malformed")
    transformed_initial = {state_map[state_id] for state_id in initial}
    if transformed_initial != initial:
        raise ValueError("slot swap does not preserve the initial-state set")

    state_map_rows = [{"from": source, "to": state_map[source]} for source in sorted(state_map)]
    edge_rows = [
        {"from": source, "action": action, "to": target}
        for source, action, target in sorted(transformed_edges)
    ]
    fixed_states = sum(source == target for source, target in state_map.items())
    return {
        "state_count": len(states),
        "edge_count": len(edges),
        "action_count": len(raw_actions),
        "initial_state_count": len(initial),
        "fixed_state_count": fixed_states,
        "swapped_state_pair_count": (len(states) - fixed_states) // 2,
        "state_map_sha256": sha256_bytes(
            json.dumps(state_map_rows, sort_keys=True, separators=(",", ":")).encode()
        ),
        "transformed_edge_set_sha256": sha256_bytes(
            json.dumps(edge_rows, sort_keys=True, separators=(",", ":")).encode()
        ),
    }


def build() -> dict[str, Any]:
    basis = load_basis()
    proof = prove_automorphism(basis)
    imported_configs = sorted(
        path.relative_to(PACKAGE).as_posix() for path in (PACKAGE / "upstream").rglob("*.cfg")
    )
    expected_config = SOURCE_CONFIG.relative_to(PACKAGE).as_posix()
    if imported_configs != [expected_config]:
        raise ValueError(f"unexpected imported upstream config inventory: {imported_configs}")
    return {
        "schema_version": "1.0",
        "artifact_kind": "bounded_robustness_evidence",
        "task_id": TASK_ID,
        "diagnostic_only": True,
        "official_pass": None,
        "method": {
            "kind": "exact_action_preserving_graph_automorphism",
            "transformation": "rename buffer slots 1 and 2 everywhere in the projected state",
            "changes_source_or_scope": False,
            "uses_only_committed_exact_projected_graph": True,
            "fail_closed": True,
        },
        "checks": {
            "state_bijection": "pass",
            "transformation_involution": "pass",
            "initial_state_set_preserved": "pass",
            "action_labels_preserved": "pass",
            "labelled_edge_set_preserved": "pass",
        },
        "proof": proof,
        "configuration_robustness": {
            "state": "incomplete",
            "full_constant_and_configuration_gate_complete": False,
            "alternate_upstream_config_exists_in_pinned_import": False,
            "imported_upstream_configs": imported_configs,
            "reason": (
                "The pinned imported upstream source provides only the selected configuration. "
                "The slot automorphism is useful bounded robustness evidence, but it does not "
                "validate an alternate upstream constant assignment or finite configuration."
            ),
        },
        "claims": {
            "bounded_slot_permutation_automorphism": True,
            "alternate_constant_or_configuration_robustness": False,
            "full_robustness_gate": False,
            "unbounded_robustness": False,
            "official_benchmark_pass": None,
        },
        "provenance": {
            "generator": {
                "path": "src/tla_dataset_curator/evidence/build_cactus_robustness_evidence.py",
                "sha256": sha256(Path(__file__)),
            },
            "projected_trace_basis": {
                "path": BASIS.relative_to(ROOT).as_posix(),
                "sha256": sha256(BASIS),
            },
            "manifest": {
                "path": MANIFEST.relative_to(ROOT).as_posix(),
                "sha256": sha256(MANIFEST),
            },
            "source_module": {
                "path": SOURCE_MODULE.relative_to(ROOT).as_posix(),
                "sha256": sha256(SOURCE_MODULE),
            },
            "selected_source_config": {
                "path": SOURCE_CONFIG.relative_to(ROOT).as_posix(),
                "sha256": sha256(SOURCE_CONFIG),
            },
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
            raise SystemExit(f"stale robustness evidence: {OUTPUT.relative_to(ROOT)}")
        return 0
    OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
