#!/usr/bin/env python3
"""Join fail-closed source evidence for the cigarette-smokers task."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "cigarette-smokers-synchronization"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
OUTPUT = PACKAGE / "calibration-evidence.yaml"
GENERATOR = ROOT / "scripts/build_cigarette_smokers_calibration_evidence.py"
FILES = {
    "dossier": PACKAGE / "finite-evaluation-dossier.yaml",
    "identity": ROOT / "registry/declared-surface-cigarette-smokers-exact-config-v1.json",
    "contract": PACKAGE / "semantic-contract.yaml",
    "config": PACKAGE / "semantic-small.cfg",
    "action": PACKAGE / "action-reachability.json",
    "positive": PACKAGE / "projected-trace-basis.json",
    "negative": PACKAGE / "negative-trace-basis.json",
    "corpus": PACKAGE / "trace-corpus.yaml",
    "replay": PACKAGE / "trace-replay-audit.json",
    "properties": PACKAGE / "candidate-property-robustness-audit.json",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML mapping: {path}")
    return value


def require_diagnostic(value: dict[str, Any], label: str) -> None:
    if value.get("task_id") != TASK_ID or value.get("diagnostic_only") is not True:
        raise ValueError(f"{label} is not task-local diagnostic evidence")
    if value.get("official_pass", "missing") is not None:
        raise ValueError(f"{label} makes an official-pass claim")


def build() -> dict[str, Any]:
    dossier, contract = load_yaml(FILES["dossier"]), load_yaml(FILES["contract"])
    identity, action, positive, negative, replay, properties = (
        load_json(FILES[name]) for name in ("identity", "action", "positive", "negative", "replay", "properties")
    )
    if identity.get("diagnostic_only") is not True or identity.get("official_pass", "missing") is not None:
        raise ValueError("identity is not diagnostic-only evidence")
    for value, label in ((action, "action"), (positive, "positive"), (negative, "negative"),
                         (replay, "replay"), (properties, "properties")):
        require_diagnostic(value, label)
    tasks = identity.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("identity must contain one task")
    identity_task = tasks[0]
    directions = identity_task.get("directions", {})
    if (
        identity_task.get("task_id") != TASK_ID or identity_task.get("classification") != "pass"
        or identity_task.get("semantic_pass") is not True
        or set(directions) != {"candidate_behavior_in_oracle", "oracle_behavior_in_candidate"}
        or any(record.get("verdict") != "pass" for record in directions.values())
    ):
        raise ValueError("exact identity directions did not pass")
    expected_variables = ["smokers", "dealer"]
    expected_constants = ["Ingredients", "Offers"]
    if (
        contract.get("variables") != expected_variables or contract.get("constants") != expected_constants
        or contract.get("init_operator") != "Init" or contract.get("next_operator") != "Next"
        or contract.get("config_scope_substitutions") != {
            "Ingredients": "IngredientsVal", "Offers": "OffersVal"
        }
    ):
        raise ValueError("semantic contract differs")
    coverage = action.get("coverage", {})
    if coverage.get("every_required_action_reachable") is not True or coverage.get("unreachable_actions") != []:
        raise ValueError("action reachability is incomplete")
    graph = positive.get("projected_graph", {})
    if (
        positive.get("exhaustion", {}).get("distinct_raw_states") != 6
        or len(graph.get("edges", [])) != 12 or len(positive.get("positive_traces", [])) != 20
        or len(negative.get("negative_traces", [])) != 20
        or negative.get("provenance", {}).get("positive_trace_basis", {}).get("sha256") != sha256(FILES["positive"])
    ):
        raise ValueError("bounded trace bases are incomplete")
    if replay.get("summary") != {"failed": [], "negative": 20, "positive": 20, "traces": 40, "validated": 40}:
        raise ValueError("candidate trace replay is incomplete")
    if replay.get("inputs", {}).get("positive_trace_basis_sha256") != sha256(FILES["positive"]):
        raise ValueError("replay is not bound to trace evidence")
    safety, controls = properties.get("configured_safety", {}), properties.get("source_authored_controls", {})
    limitations = properties.get("limitations", {})
    if (
        safety.get("invariants") != ["TypeOK", "AtMostOne"] or safety.get("all_passed") is not True
        or safety.get("all_counts_identical") is not True or len(safety.get("runs", [])) != 3
        or controls != {"mutant_controls": 0, "negative_control_configs": 0, "total_configs": 2}
    ):
        raise ValueError("source-backed property evidence differs")
    if not (
        limitations.get("retained_source_authored_mutants") == 0
        and limitations.get("required_retained_mutants") == 12
        and limitations.get("mutant_gate_complete") is False
        and limitations.get("fairness_discrimination_complete") is False
        and limitations.get("robustness_gate_complete") is False
    ):
        raise ValueError("fail-closed limitations differ")
    if dossier.get("claims", {}).get("official_benchmark_pass", "missing") is not None:
        raise ValueError("finite dossier makes an official claim")

    checks = {
        "pinned_source_and_license": {"state": "pass", "evidence": {
            "dossier": ref(FILES["dossier"]), "repository": dossier["upstream"]["repository"],
            "commit": dossier["upstream"]["commit"], "verified_files": dossier["upstream"]["artifact_files"]}},
        "exact_finite_config": {"state": "pass", "evidence": {
            "config": ref(FILES["config"]), "scope": dossier["finite_scope"]["constants_only"]}},
        "observable_state_binding": {"state": "pass", "evidence": {
            "contract": ref(FILES["contract"]), "constants": expected_constants,
            "variables": expected_variables}},
        "init_next_binding": {"state": "pass", "evidence": {
            "contract": ref(FILES["contract"]), "init": "Init", "next": "Next"}},
        "constants_substitutions_and_constraints": {"state": "pass", "evidence": {
            "config": ref(FILES["config"]), "substitutions": contract["config_scope_substitutions"],
            "scope_operators": contract["config_scope_operators"]}},
        "exact_identity_both_directions": {"state": "pass", "evidence": {
            "report": ref(FILES["identity"]), "directions": directions}},
        "required_action_reachability": {"state": "pass", "evidence": {
            "report": ref(FILES["action"]), "actions": coverage["reachable_actions"]}},
        "positive_and_negative_trace_discrimination": {"state": "pass", "evidence": {
            "positive_basis": ref(FILES["positive"]), "negative_basis": ref(FILES["negative"]),
            "corpus": ref(FILES["corpus"]), "replay": ref(FILES["replay"]),
            "positive_admitted": 20, "negative_rejected": 20}},
        "protocol_mutant_discrimination": {"state": "incomplete", "evidence": {
            "audit": ref(FILES["properties"]), "retained_source_authored_mutants": 0,
            "required_retained_mutants": 12},
            "reason": "The two pinned upstream configs contain no designated negative or mutant control."},
        "hidden_safety_properties": {"state": "pass", "evidence": {
            "audit": ref(FILES["properties"]), "configured_invariants": ["TypeOK", "AtMostOne"],
            "candidate_and_source_bindings": 3, "verdict": "pass_exhausted"}},
        "liveness_and_fairness_when_applicable": {"state": "partial", "evidence": {
            "audit": ref(FILES["properties"]), "source_fair_spec": "Spec /\\ WF_vars(Next)",
            "configured_by_upstream": False, "temporal_property": "unsupported"},
            "reason": "FairSpec exists, but no pinned config selects it and the source defines no temporal property."},
        "constant_and_permutation_robustness": {"state": "partial", "evidence": {
            "audit": ref(FILES["properties"]), "source_authored_same_scope_bindings": 2,
            "same_scope_binding_verdict": "pass", "alternate_scope": "unsupported"},
            "reason": "Both source-authored bindings pass, but no alternate upstream finite scope exists."},
    }
    passed = sum(item["state"] == "pass" for item in checks.values())
    incomplete = [name for name, item in checks.items() if item["state"] != "pass"]
    return {
        "schema_version": "1.0", "artifact_kind": "calibration_evidence_dossier",
        "generation": {"mode": "mechanical_source_evidence_join_v1", "generator": ref(GENERATOR),
                       "creates_protocol_semantics": False, "creates_properties_or_scopes": False,
                       "diagnostic_only": True},
        "task_id": TASK_ID, "checks": checks,
        "reviews": {"required": 2, "completed": 0, "state": "missing"},
        "summary": {"required_check_count": 12, "passed_check_count": passed,
                    "incomplete_checks": incomplete, "required_checks_complete": False,
                    "independent_reviews_complete": False, "calibration_accepted": False,
                    "official_pass": None},
    }


def rendered() -> bytes:
    return yaml.safe_dump(build(), sort_keys=False, width=120).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = rendered()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale cigarette-smokers calibration evidence: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
