#!/usr/bin/env python3
"""Join fail-closed ArmoniK task-processing calibration evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "armonik-task-processing-1"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
OUTPUT = PACKAGE / "calibration-evidence.yaml"
SCRIPT = Path(__file__).resolve()
MANIFEST = PACKAGE / "breadth-task.yaml"
CONTRACT = PACKAGE / "semantic-contract.yaml"
INTERFACE = PACKAGE / "observable-interface.yaml"
CONFIG = PACKAGE / "semantic-small.cfg"
IDENTITY = ROOT / "registry/declared-surface-armonik-task-processing-1-exact-config-v1.json"
ACTION = PACKAGE / "action-reachability.json"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
CORPUS = PACKAGE / "trace-corpus.yaml"
REPLAY = PACKAGE / "trace-replay-audit.json"
PROPERTIES = PACKAGE / "candidate-property-robustness-audit.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a mapping")
    return value


def load_json(path: Path) -> dict[str, Any]:
    return mapping(json.loads(path.read_text(encoding="utf-8")), path.name)


def load_yaml(path: Path) -> dict[str, Any]:
    return mapping(yaml.safe_load(path.read_text(encoding="utf-8")), path.name)


def header(value: dict[str, Any], label: str) -> None:
    if value.get("task_id") != TASK_ID or value.get("diagnostic_only") is not True:
        raise ValueError(f"{label} is not diagnostic evidence for this task")
    if value.get("official_pass", "missing") is not None:
        raise ValueError(f"{label} makes an official-pass claim")


def build() -> dict[str, Any]:
    manifest = load_yaml(MANIFEST)
    contract = load_yaml(CONTRACT)
    interface = load_yaml(INTERFACE)
    identity_report = load_json(IDENTITY)
    action = load_json(ACTION)
    positive = load_json(POSITIVE)
    negative = load_json(NEGATIVE)
    replay = load_json(REPLAY)
    properties = load_json(PROPERTIES)
    if manifest.get("task_id") != TASK_ID:
        raise ValueError("manifest task differs")
    verified = []
    for item in manifest.get("local_files", []):
        path = PACKAGE / item["local_path"]
        if not path.is_file() or sha256(path) != item.get("sha256"):
            raise ValueError(f"manifest file hash differs: {path}")
        verified.append({"role": item["role"], "path": path.relative_to(ROOT).as_posix(),
                         "sha256": item["sha256"]})
    if contract != {
        "schema_version": "1.0", "oracle_module": "TaskProcessing1",
        "candidate_module": "Solution", "constants": ["Task"], "variables": ["taskState"],
        "config_scope_extends": ["FiniteSets"],
        "config_scope_exported_operators": ["IsFiniteSet"],
        "exported_operator_substitutions": {"IsDenumerableSet": "IsFiniteSet"},
        "init_operator": "Init", "next_operator": "Next", "allow_stuttering": True,
        "oracle_init_operator_path": ["Init"], "oracle_next_operator_path": ["Next"],
    }:
        raise ValueError("promoted semantic contract differs")
    if (interface.get("task_id") != TASK_ID
            or interface.get("generation") != "fail_closed_prompt_surface_v1"
            or interface.get("interface", {}).get("constants") != ["Task"]
            or interface.get("interface", {}).get("variables") != ["taskState"]
            or interface.get("interface", {}).get("actions") != []
            or len(interface.get("interface", {}).get("operators", [])) != 32):
        raise ValueError("task-local observable interface differs")
    config_text = CONFIG.read_text(encoding="utf-8")
    if config_text != "CONSTANTS\n    Task = {t, u, v}\n    IsDenumerableSet <- IsFiniteSet\n":
        raise ValueError("promoted finite config differs")
    tasks = identity_report.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact identity task count differs")
    identity = tasks[0]
    directions = identity.get("directions", {})
    if (identity.get("task_id") != TASK_ID or identity.get("classification") != "pass"
            or identity.get("semantic_pass") is not True
            or set(directions) != {"candidate_behavior_in_oracle", "oracle_behavior_in_candidate"}
            or any((item.get("verdict"), item.get("states_generated"),
                    item.get("distinct_states"), item.get("depth")) != ("pass", 1339, 216, 6)
                   for item in directions.values())):
        raise ValueError("exact finite identity differs")
    for value, label in ((action, "action"), (positive, "positive"), (negative, "negative"),
                         (replay, "replay"), (properties, "properties")):
        header(value, label)
    actions = positive.get("projected_graph", {}).get("actions")
    if (positive.get("exhaustion") != {"states_generated": 1123, "distinct_raw_states": 216,
                                       "search_depth": 6, "states_left_on_queue": 0}
            or len(positive.get("projected_graph", {}).get("states", [])) != 216
            or len(positive.get("projected_graph", {}).get("edges", [])) != 1122
            or positive.get("positive_trace_coverage", {}).get("trace_count") != 20
            or negative.get("coverage", {}).get("trace_count") != 20
            or negative.get("coverage", {}).get("actions") != actions):
        raise ValueError("exact trace evidence differs")
    coverage = action.get("coverage", {})
    if (coverage.get("source_disjunct_count"), coverage.get("reachable_disjunct_count"),
            coverage.get("every_required_action_reachable")) != (8, 8, True):
        raise ValueError("required action coverage differs")
    if replay.get("summary") != {"traces": 40, "positive": 20, "negative": 20,
                                 "validated": 40, "failed": []}:
        raise ValueError("candidate replay summary differs")
    corpus = yaml.safe_load(CORPUS.read_text(encoding="utf-8"))
    witnesses = corpus.get("witnesses", []) if isinstance(corpus, dict) else []
    if len(witnesses) != 40 or not all(item.get("machine_validated") for item in witnesses):
        raise ValueError("machine-validated trace corpus differs")
    configured = properties.get("configured_candidate", {})
    permutations = properties.get("task_name_permutation_robustness", {})
    fairness = properties.get("fairness_discrimination", {})
    controls = properties.get("source_negative_controls", {})
    if (configured.get("source_candidate_result_match") is not True
            or configured.get("source_candidate_projected_graph_match") is not True
            or configured.get("safety_gate") != "pass"
            or configured.get("liveness_under_configured_fairness_gate") != "pass"
            or permutations.get("all_permutations_pass") is not True
            or permutations.get("permutation_count") != 6
            or fairness.get("gate") != "pending" or controls.get("gate") != "pending"):
        raise ValueError("property, robustness, or unsupported-control evidence differs")
    action_counts = {item["name"]: item["projected_edge_count"]
                     for item in action.get("source_actions", [])}
    checks: dict[str, Any] = {
        "pinned_source_and_license": {"state": "pass", "evidence": {
            "manifest": ref(MANIFEST), "repository": manifest["source"]["repository"],
            "commit": manifest["source"]["commit"], "verified_files": verified}},
        "exact_finite_config": {"state": "pass", "evidence": {
            "config": ref(CONFIG), "scope": config_text.rstrip()}},
        "observable_state_binding": {"state": "pass", "evidence": {
            "contract": ref(CONTRACT), "interface": ref(INTERFACE),
            "constants": ["Task"], "variables": ["taskState"]}},
        "init_next_binding": {"state": "pass", "evidence": {
            "contract": ref(CONTRACT), "init": ["Init"], "next": ["Next"]}},
        "constants_substitutions_and_constraints": {"state": "pass", "evidence": {
            "config": ref(CONFIG), "Task": "{t, u, v}",
            "operator_substitution": {"IsDenumerableSet": "IsFiniteSet"}}},
        "exact_identity_both_directions": {"state": "pass", "evidence": {
            "report": ref(IDENTITY), "directions": directions, "bounded_only": True}},
        "required_action_reachability": {"state": "pass", "evidence": {
            "report": ref(ACTION), "actions": actions, "projected_edge_counts": action_counts}},
        "positive_and_negative_trace_discrimination": {"state": "pass", "evidence": {
            "positive_basis": ref(POSITIVE), "negative_basis": ref(NEGATIVE),
            "candidate_corpus": ref(CORPUS), "candidate_replay": ref(REPLAY),
            "positive_admitted": 20, "negative_rejected": 20}},
        "protocol_mutant_discrimination": {"state": "pending", "reason":
            "the selected pinned upstream package contains no source-authored mutant or bad variant; none was invented",
            "evidence": {"audit": ref(PROPERTIES), "invented_mutants_created": False}},
        "hidden_safety_properties": {"state": "pass", "evidence": {
            "audit": ref(PROPERTIES), "configured_invariants": ["TypeOk"],
            "source_candidate_match": True}},
        "liveness_and_fairness_when_applicable": {"state": "partial", "reason":
            "all five configured temporal properties pass under source Fairness, but the pinned package has no designated unfair case",
            "evidence": {"audit": ref(PROPERTIES), "configured_temporal_properties":
                configured["source"]["configured_temporal_properties"],
                "source_fairness": "Fairness in Spec", "fairness_discrimination": "unsupported"}},
        "constant_and_permutation_robustness": {"state": "partial", "reason":
            "all six task-name permutations pass, but the pinned package has no alternate finite scope",
            "evidence": {"audit": ref(PROPERTIES), "task_name_permutations": 6,
                         "alternate_scope": "unsupported"}},
    }
    incomplete = [name for name, value in checks.items() if value["state"] != "pass"]
    passed = len(checks) - len(incomplete)
    blockers = [f"required_check_incomplete:{name}" for name in incomplete]
    blockers += ["independent_reviews_missing:2", "calibration_decision_missing"]
    return {
        "schema_version": "1.0", "artifact_kind": "calibration_evidence_dossier",
        "generation": {"mode": "mechanical_task_local_evidence_join_v1",
                       "generator": ref(SCRIPT), "creates_protocol_semantics": False,
                       "creates_properties_or_scopes": False, "diagnostic_only": True},
        "task_id": TASK_ID, "checks": checks,
        "reviews": {"required": 2, "completed": 0, "state": "missing"},
        "summary": {"required_check_count": len(checks), "passed_check_count": passed,
                    "incomplete_checks": incomplete, "required_checks_complete": False,
                    "independent_reviews_complete": False, "calibration_accepted": False,
                    "eligible_for_accepted_calibration_decision": False,
                    "official_pass": None, "blockers": blockers},
    }


def rendered() -> bytes:
    return yaml.safe_dump(build(), sort_keys=False, width=100).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = rendered()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale ArmoniK calibration dossier: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
