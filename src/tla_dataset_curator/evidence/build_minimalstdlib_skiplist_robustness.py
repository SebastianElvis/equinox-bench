#!/usr/bin/env python3
"""Build fail-closed robustness evidence for the pinned skip-list task."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
MANIFEST = PACKAGE / "task.yaml"
IDENTITY = PACKAGE / "analysis/semantic-validation/identity.yaml"
BASIS = PACKAGE / "projected-trace-basis.json"
PROPERTY_AUDIT = PACKAGE / "candidate-property-audit.json"
OUTPUT = PACKAGE / "robustness-evidence.json"
SOURCE = PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla"
KEY_SET_FIELDS = {"present", "tomb", "retired", "fullyUnlinked"}
SCOPE = re.compile(r"(?m)^\s*(Keys|Threads|Cpus)\s*=\s*\{([^}]*)\}\s*$")


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.relative_to(ROOT)} must contain a JSON mapping")
    return value


def canonical(values: dict[str, str]) -> str:
    return json.dumps(values, sort_keys=True, separators=(",", ":"))


def swap_key_set(value: str) -> str:
    mapping = {"{}": "{}", "{1}": "{2}", "{2}": "{1}", "{1, 2}": "{1, 2}"}
    if value not in mapping:
        raise ValueError(f"unexpected exact-scope key set: {value!r}")
    return mapping[value]


def swap_single_key_sequence(value: str) -> str:
    mapping = {"<<1>>": "<<2>>", "<<2>>": "<<1>>"}
    if value not in mapping:
        raise ValueError(f"unexpected exact-scope opKey function: {value!r}")
    return mapping[value]


def swap_two_key_function(value: str) -> str:
    match = re.fullmatch(r"<<([^,<>]+), ([^,<>]+)>>", value)
    if match is None:
        raise ValueError(f"unexpected exact-scope retiredAt function: {value!r}")
    return f"<<{match.group(2)}, {match.group(1)}>>"


def swap_keys(values: dict[str, str]) -> dict[str, str]:
    required = KEY_SET_FIELDS | {"opKey", "retiredAt"}
    if not required <= values.keys():
        raise ValueError(f"projected state lacks key-sensitive fields: {sorted(required - values.keys())}")
    transformed = dict(values)
    for field in KEY_SET_FIELDS:
        transformed[field] = swap_key_set(values[field])
    transformed["opKey"] = swap_single_key_sequence(values["opKey"])
    transformed["retiredAt"] = swap_two_key_function(values["retiredAt"])
    return transformed


def prove_key_graph_symmetry(basis: dict[str, Any]) -> dict[str, Any]:
    if basis.get("task_id") != TASK_ID:
        raise ValueError("projected graph has the wrong task id")
    exhaustion = basis.get("exhaustion")
    graph = basis.get("projected_graph")
    if not isinstance(exhaustion, dict) or exhaustion.get("states_left_on_queue") != 0:
        raise ValueError("projected graph is not exhausted")
    if not isinstance(graph, dict):
        raise ValueError("projected graph is missing")
    raw_states, raw_edges, raw_initial = (
        graph.get("states"),
        graph.get("edges"),
        graph.get("initial_state_ids"),
    )
    if not all(isinstance(item, list) for item in (raw_states, raw_edges, raw_initial)):
        raise ValueError("projected graph collections are malformed")

    states: dict[str, dict[str, str]] = {}
    by_value: dict[str, str] = {}
    for row in raw_states:
        if not isinstance(row, dict) or not isinstance(row.get("state_id"), str):
            raise ValueError("projected state is malformed")
        values = row.get("values")
        if not isinstance(values, dict) or not all(
            isinstance(key, str) and isinstance(value, str) for key, value in values.items()
        ):
            raise ValueError("projected state values are malformed")
        state_id = row["state_id"]
        key = canonical(values)
        if state_id in states or key in by_value:
            raise ValueError("projected graph has duplicate states")
        states[state_id] = values
        by_value[key] = state_id
    if len(states) != exhaustion.get("distinct_raw_states"):
        raise ValueError("projected state count differs from exhaustion evidence")

    state_map: dict[str, str] = {}
    absent = []
    for state_id, values in states.items():
        transformed = swap_keys(values)
        if swap_keys(transformed) != values:
            raise ValueError("key swap is not an involution")
        target = by_value.get(canonical(transformed))
        if target is None:
            absent.append(state_id)
        else:
            state_map[state_id] = target
    state_bijection = not absent and len(set(state_map.values())) == len(states)

    edges = {
        (row.get("from_state_id"), row.get("action"), row.get("to_state_id"))
        for row in raw_edges
        if isinstance(row, dict)
    }
    if len(edges) != len(raw_edges) or any(
        not all(isinstance(part, str) for part in edge) for edge in edges
    ):
        raise ValueError("projected edge set is malformed or duplicated")
    transformed_edges = (
        {(state_map[source], action, state_map[target]) for source, action, target in edges}
        if state_bijection
        else set()
    )
    edge_set_preserved = state_bijection and transformed_edges == edges

    initial = set(raw_initial)
    if not initial or not initial <= states.keys():
        raise ValueError("initial state set is empty or malformed")
    transformed_initial = (
        {state_map[state_id] for state_id in initial} if state_bijection else set()
    )
    initial_set_preserved = transformed_initial == initial
    rows = [{"from": source, "to": state_map[source]} for source in sorted(state_map)]
    return {
        "transformation": "swap exact key values 1 and 2 in every key-sensitive field",
        "state_count": len(states),
        "edge_count": len(edges),
        "initial_state_count": len(initial),
        "transformed_initial_state_ids": sorted(transformed_initial),
        "missing_transformed_state_count": len(absent),
        "state_bijection": "pass" if state_bijection else "fail",
        "transformation_involution": "pass",
        "labelled_edge_set_preserved": "pass" if edge_set_preserved else "fail",
        "initial_state_set_preserved": "pass" if initial_set_preserved else "fail",
        "state_map_sha256": sha256_bytes(
            json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
        ),
        "reason": (
            None
            if initial_set_preserved
            else "The upstream Init uses CHOOSE for opKey. TLC selects key 1, and the key-swapped initial valuation is absent from the exact reachable graph."
        ),
    }


def parse_scopes(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    configs = manifest.get("source", {}).get("configs")
    if not isinstance(configs, list) or len(configs) != 5:
        raise ValueError("manifest must pin exactly five upstream configs")
    records = []
    for upstream_path in configs:
        path = PACKAGE / "upstream" / upstream_path
        text = path.read_text(encoding="utf-8")
        values: dict[str, list[int]] = {}
        for name, body in SCOPE.findall(text):
            values[name] = [int(item.strip()) for item in body.split(",") if item.strip()]
        if set(values) != {"Keys", "Threads", "Cpus"}:
            raise ValueError(f"could not parse exact participant scopes from {upstream_path}")
        records.append(
            {
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256(path),
                "scope": values,
                "nontrivial_permutations": {
                    name: len(items) > 1 for name, items in values.items()
                },
            }
        )
    return records


def validate_multiple_config_evidence(audit: dict[str, Any], scopes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if audit.get("task_id") != TASK_ID:
        raise ValueError("candidate property audit has the wrong task id")
    summary = audit.get("summary")
    cases = audit.get("cases")
    if not isinstance(summary, dict) or not isinstance(cases, list):
        raise ValueError("candidate property audit is malformed")
    if summary.get("config_count") != 5 or len(cases) != 5:
        raise ValueError("candidate property audit does not cover all five configs")
    scope_by_path = {item["path"]: item for item in scopes}
    records = []
    for case in cases:
        config = case.get("config", {})
        source = case.get("source", {})
        candidate = case.get("candidate", {})
        path = config.get("path")
        if path not in scope_by_path or config.get("sha256") != scope_by_path[path]["sha256"]:
            raise ValueError("candidate property audit config differs from pinned scope")
        if config.get("bytes_unchanged") is not True:
            raise ValueError("candidate property audit changed an upstream config")
        if case.get("graph_and_coverage_match") is not True:
            raise ValueError("source and exact candidate graph or coverage differ")
        if source.get("complete_exhaustive_search") is not True or candidate.get("complete_exhaustive_search") is not True:
            raise ValueError("source or exact candidate did not exhaust")
        for field in ("states_generated", "distinct_states", "depth", "coverage"):
            if source.get(field) != candidate.get(field):
                raise ValueError(f"source and exact candidate differ in {field}")
        if source.get("exit_code") != 0 or candidate.get("exit_code") != 0:
            raise ValueError("a positive upstream config did not pass")
        records.append(
            {
                "case_id": case.get("case_id"),
                "config_path": path,
                "config_sha256": config["sha256"],
                "specification": case.get("configured", {}).get("specification"),
                "properties": case.get("configured", {}).get("properties"),
                "states_generated": candidate["states_generated"],
                "distinct_states": candidate["distinct_states"],
                "depth": candidate["depth"],
                "source_candidate_graph_and_coverage_match": True,
            }
        )
    if {item["config_path"] for item in records} != set(scope_by_path):
        raise ValueError("candidate property audit config inventory is incomplete")
    return records


def build() -> dict[str, Any]:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("task_id") != TASK_ID:
        raise ValueError("manifest has the wrong task id")
    identity = load_json(IDENTITY)
    record = identity.get("tasks")
    if not isinstance(record, list) or len(record) != 1 or record[0].get("classification") != "pass":
        raise ValueError("exact identity evidence is not a single passing task")
    source_text = SOURCE.read_text(encoding="utf-8")
    choose_line = "opKey = [t \\in Threads |-> CHOOSE k \\in Keys : TRUE]"
    if source_text.count(choose_line) != 2:
        raise ValueError("source-defined Init/InitRemoveScenario opKey choice changed")
    scopes = parse_scopes(manifest)
    audit = load_json(PROPERTY_AUDIT)
    config_results = validate_multiple_config_evidence(audit, scopes)
    key_proof = prove_key_graph_symmetry(load_json(BASIS))
    key_automorphism = all(
        key_proof[field] == "pass"
        for field in ("state_bijection", "labelled_edge_set_preserved", "initial_state_set_preserved")
    )
    return {
        "schema_version": "1.0",
        "artifact_kind": "bounded_robustness_evidence",
        "task_id": TASK_ID,
        "diagnostic_only": True,
        "official_pass": None,
        "method": {
            "uses_only_pinned_upstream_source_and_configs": True,
            "changes_source_config_constants_scope_or_predicates": False,
            "exact_candidate_is_header_only_identity_candidate": True,
            "fail_closed": True,
        },
        "multiple_upstream_configuration_check": {
            "state": "pass",
            "config_count": 5,
            "results": config_results,
        },
        "permutation_checks": {
            "keys": {
                "state": "pass" if key_automorphism else "fail",
                "source_initial_choice": {
                    "text": choose_line,
                    "occurrences": 2,
                    "lines": [
                        index + 1
                        for index, line in enumerate(source_text.splitlines())
                        if choose_line in line
                    ],
                },
                "proof": key_proof,
            },
            "threads": {
                "state": "not_machine_checked",
                "applicable_config": next(
                    item["path"] for item in scopes if len(item["scope"]["Threads"]) > 1
                ),
                "reason": "The only nontrivial thread scope has 1,011,937 states, but no exact labelled projected graph is committed for that config.",
            },
            "cpus": {
                "state": "not_applicable",
                "reason": "Every pinned upstream config has the singleton CPU scope {1}.",
            },
        },
        "scope_inventory": scopes,
        "claims": {
            "exact_candidate_passes_all_pinned_upstream_configs": True,
            "bounded_key_permutation_automorphism": key_automorphism,
            "bounded_thread_permutation_automorphism": False,
            "nontrivial_cpu_permutation_exists": False,
            "full_robustness_gate": False,
            "unbounded_robustness": False,
            "official_benchmark_pass": None,
        },
        "remaining_gaps": [
            "The exact key swap does not preserve the source-defined reachable graph or initial-state set because Init uses CHOOSE for opKey.",
            "No exact labelled graph is committed for the two-thread interrupt-reentrancy scope.",
            "The pinned configs contain no nontrivial CPU permutation.",
        ],
        "provenance": {
            "generator": {"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__))},
            "manifest": {"path": MANIFEST.relative_to(ROOT).as_posix(), "sha256": sha256(MANIFEST)},
            "source": {"path": SOURCE.relative_to(ROOT).as_posix(), "sha256": sha256(SOURCE)},
            "exact_identity": {"path": IDENTITY.relative_to(ROOT).as_posix(), "sha256": sha256(IDENTITY)},
            "projected_trace_basis": {"path": BASIS.relative_to(ROOT).as_posix(), "sha256": sha256(BASIS)},
            "candidate_property_audit": {"path": PROPERTY_AUDIT.relative_to(ROOT).as_posix(), "sha256": sha256(PROPERTY_AUDIT)},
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
