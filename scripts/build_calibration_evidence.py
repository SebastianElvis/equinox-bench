#!/usr/bin/env python3
"""Build fail-closed calibration evidence from pinned task artifacts.

This script does not create traces, mutants, properties, finite scopes, or
review decisions.  It only joins evidence that already exists in a task
package and in the upstream-property audit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
GENERATOR = "scripts/build_calibration_evidence.py"
REQUIRED_DIRECTIONS = {
    "oracle_behavior_in_candidate",
    "candidate_behavior_in_oracle",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a mapping")
    return value


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a mapping")
    return value


def evidence_ref(path: Path) -> dict[str, str]:
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "sha256": sha256(path),
    }


def validate_positive_trace_basis(
    task_id: str,
    path: Path,
    required_actions: list[str],
) -> tuple[bool, dict[str, Any]]:
    basis = load_json(path)
    graph = basis.get("projected_graph", {})
    states = graph.get("states", [])
    edges = graph.get("edges", [])
    initials = set(graph.get("initial_state_ids", []))
    actions = set(graph.get("actions", []))
    traces = basis.get("positive_traces", [])
    coverage = basis.get("positive_trace_coverage", {})
    values = {item.get("state_id"): item.get("values") for item in states}
    edge_set = {
        (item.get("from_state_id"), item.get("action"), item.get("to_state_id"))
        for item in edges
    }
    valid_traces = True
    seen: set[str] = set()
    covered: set[str] = set()
    for trace in traces:
        steps = trace.get("steps", [])
        signature = json.dumps(steps, sort_keys=True, separators=(",", ":"))
        if (
            not steps
            or signature in seen
            or trace.get("initial_state_id") not in initials
            or steps[0].get("from_state_id") != trace.get("initial_state_id")
        ):
            valid_traces = False
            break
        seen.add(signature)
        previous = trace.get("initial_state_id")
        for step in steps:
            edge = (
                step.get("from_state_id"),
                step.get("action"),
                step.get("to_state_id"),
            )
            if (
                step.get("from_state_id") != previous
                or edge not in edge_set
                or step.get("post") != values.get(step.get("to_state_id"))
            ):
                valid_traces = False
                break
            covered.add(step["action"])
            previous = step["to_state_id"]
        if not valid_traces:
            break

    provenance_ok = True
    provenance = basis.get("provenance", {})
    refs = [
        provenance.get("extractor", {}),
        provenance.get("trace_selection", {}),
        provenance.get("manifest", {}),
        provenance.get("semantic_contract", {}),
        provenance.get("semantic_small_config", {}),
        provenance.get("finite_evaluation_dossier", {}),
        *provenance.get("source_modules", []),
    ]
    for ref in refs:
        relative = ref.get("path")
        expected_hash = ref.get("sha256")
        local = ROOT / relative if isinstance(relative, str) else None
        if (
            local is None
            or not local.is_file()
            or not isinstance(expected_hash, str)
            or sha256(local) != expected_hash
        ):
            provenance_ok = False
            break

    passed = (
        basis.get("task_id") == task_id
        and basis.get("diagnostic_only") is True
        and basis.get("official_pass", "missing") is None
        and basis.get("claims", {}).get("machine_extracted_from_exhausted_oracle_graph")
        is True
        and basis.get("claims", {}).get("machine_selected_action_coverage") is True
        and basis.get("trace_shortfall") == 0
        and len(traces) >= 20
        and valid_traces
        and provenance_ok
        and actions == set(required_actions) == covered
        and coverage.get("all_projected_actions_covered") is True
        and set(coverage.get("actions", [])) == covered
    )
    return passed, {
        "corpus": evidence_ref(path),
        "trace_count": len(traces),
        "covered_actions": sorted(covered),
        "full_state_projection": len(states)
        == basis.get("exhaustion", {}).get("distinct_raw_states"),
        "all_references_hash_validated": provenance_ok,
    }


def validate_negative_trace_basis(
    task_id: str,
    path: Path,
    positive_path: Path,
    required_actions: list[str],
) -> tuple[bool, dict[str, Any]]:
    negative = load_json(path)
    positive = load_json(positive_path)
    graph = positive.get("projected_graph", {})
    states = {item["state_id"]: item["values"] for item in graph.get("states", [])}
    initials = set(graph.get("initial_state_ids", []))
    edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in graph.get("edges", [])
    }
    traces = negative.get("negative_traces", [])
    covered: set[str] = set()
    valid = len(traces) >= 20
    for trace in traces:
        steps = trace.get("steps", [])
        rejection = trace.get("expected_rejection", {})
        invalid_index = rejection.get("step_index")
        if (
            not steps
            or invalid_index != len(steps) - 1
            or trace.get("initial_state_id") not in initials
            or steps[0].get("from_state_id") != trace.get("initial_state_id")
        ):
            valid = False
            break
        previous = trace["initial_state_id"]
        for index, step in enumerate(steps):
            edge = (
                step.get("from_state_id"),
                step.get("action"),
                step.get("to_state_id"),
            )
            if (
                step.get("from_state_id") != previous
                or step.get("post") != states.get(step.get("to_state_id"))
                or (index < invalid_index and edge not in edges)
                or (index == invalid_index and edge in edges)
            ):
                valid = False
                break
            previous = step["to_state_id"]
        if not valid:
            break
        invalid = steps[invalid_index]
        if (
            rejection.get("source_state_id") != invalid["from_state_id"]
            or rejection.get("action") != invalid["action"]
            or rejection.get("invalid_target_state_id") != invalid["to_state_id"]
        ):
            valid = False
            break
        covered.add(invalid["action"])

    provenance_ok = True
    for ref in negative.get("provenance", {}).values():
        relative = ref.get("path")
        expected_hash = ref.get("sha256")
        local = ROOT / relative if isinstance(relative, str) else None
        if (
            local is None
            or not local.is_file()
            or not isinstance(expected_hash, str)
            or sha256(local) != expected_hash
        ):
            provenance_ok = False
            break
    coverage = negative.get("coverage", {})
    passed = (
        negative.get("task_id") == task_id
        and negative.get("diagnostic_only") is True
        and negative.get("official_pass", "missing") is None
        and negative.get("claims", {}).get("each_prefix_is_an_exact_graph_path")
        is True
        and negative.get("claims", {}).get(
            "each_designated_step_is_absent_from_exact_graph"
        )
        is True
        and valid
        and provenance_ok
        and covered == set(required_actions)
        and coverage.get("all_projected_actions_distinguished") is True
        and set(coverage.get("actions", [])) == covered
    )
    return passed, {
        "corpus": evidence_ref(path),
        "trace_count": len(traces),
        "distinguished_actions": sorted(covered),
        "all_references_hash_validated": provenance_ok,
    }


def check(state: str, evidence: Any, reason: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"state": state, "evidence": evidence}
    if reason is not None:
        result["reason"] = reason
    return result


def exact_identity_record(task_id: str, report: dict[str, Any]) -> dict[str, Any]:
    if (
        report.get("diagnostic_only") is not True
        or report.get("official_pass", "missing") is not None
        or report.get("execution", {}).get("audited_exact_config_semantics") is not True
    ):
        raise ValueError(f"{task_id}: identity report is not exact diagnostic evidence")
    records = report.get("tasks")
    if not isinstance(records, list) or len(records) != 1:
        raise ValueError(f"{task_id}: task-local identity report must contain one task")
    record = records[0]
    if not isinstance(record, dict) or record.get("task_id") != task_id:
        raise ValueError(f"{task_id}: identity report task differs")
    directions = record.get("directions")
    if (
        record.get("classification") != "pass"
        or record.get("semantic_pass") is not True
        or record.get("semantic_equivalence_assessed") is not True
        or not isinstance(directions, dict)
        or set(directions) != REQUIRED_DIRECTIONS
        or any(value.get("verdict") != "pass" for value in directions.values())
    ):
        raise ValueError(f"{task_id}: bidirectional exact identity did not pass")
    return record


def property_record(task_id: str, audit: dict[str, Any]) -> dict[str, Any]:
    matches = [item for item in audit.get("tasks", []) if item.get("task_id") == task_id]
    if len(matches) != 1:
        raise ValueError(f"{task_id}: expected one upstream-property audit record")
    return matches[0]


def build(task_id: str) -> dict[str, Any]:
    package = ROOT / "breadth-tasks" / task_id
    paths = {
        "manifest": package / "breadth-task.yaml",
        "interface": package / "observable-interface.yaml",
        "contract": package / "semantic-contract.yaml",
        "config": package / "semantic-small.cfg",
        "identity": package / "exact-source-identity.json",
        "smoke": package / "source-smoke.json",
        "assertion_coverage": package / "upstream-assertion-coverage.json",
        "positive_traces": package / "projected-trace-basis.json",
        "negative_traces": package / "negative-trace-basis.json",
        "liveness_audit": package / "liveness-fairness-audit.json",
        "robustness": package / "robustness-evidence.json",
        "trace_corpus": package / "trace-corpus.yaml",
        "trace_replay": package / "trace-replay-audit.json",
        "property_audit": ROOT / "registry" / "upstream-property-audit-v1.yaml",
    }
    missing_files = [name for name, path in paths.items() if not path.is_file()]
    if missing_files:
        raise ValueError(f"{task_id}: missing inputs: {', '.join(missing_files)}")

    manifest = load_yaml(paths["manifest"])
    interface = load_yaml(paths["interface"])
    contract = load_yaml(paths["contract"])
    identity = load_json(paths["identity"])
    smoke = load_json(paths["smoke"])
    assertion_coverage = load_json(paths["assertion_coverage"])
    properties = property_record(task_id, load_yaml(paths["property_audit"]))
    if any(value.get("task_id") != task_id for value in (manifest, interface)):
        raise ValueError(f"{task_id}: package identity differs")
    record = exact_identity_record(task_id, identity)

    local_files = manifest.get("local_files", [])
    verified_files: list[dict[str, Any]] = []
    for item in local_files:
        local = package / item["local_path"]
        actual = sha256(local)
        if actual != item.get("sha256"):
            raise ValueError(f"{task_id}: source hash differs: {item['local_path']}")
        verified_files.append(
            {
                "role": item.get("role"),
                "path": local.relative_to(ROOT).as_posix(),
                "sha256": actual,
            }
        )
    source = manifest.get("source", {})
    commit = source.get("commit", "")
    licenses = [item for item in verified_files if item["role"] == "license"]
    pinned_ok = bool(re.fullmatch(r"[0-9a-f]{40}", commit)) and len(licenses) == 1

    expected_constants = set(record.get("constants", []))
    expected_variables = set(record.get("variables", []))
    interface_constants = set(interface.get("interface", {}).get("constants", []))
    interface_variables = set(interface.get("interface", {}).get("variables", []))
    contract_constants = set(contract.get("constants", []))
    contract_variables = set(contract.get("variables", []))
    observable_ok = (
        expected_constants == interface_constants == contract_constants
        and expected_variables == interface_variables == contract_variables
    )

    identity_config = package / record["config_local_path"]
    exact_config_ok = (
        sha256(identity_config) == record.get("config_sha256")
        and record.get("config_upstream_path") in source.get("configs", [])
    )
    scope = record.get("scope", {})
    promoted_scope = paths["config"].read_text(encoding="utf-8")
    scope_ok = (
        promoted_scope == scope.get("constants_only", "") + "\n"
        and hashlib.sha256(scope.get("constants_only", "").encode()).hexdigest()
        == scope.get("constants_only_sha256")
    )
    init_next_ok = (
        contract.get("init_operator") == "Init"
        and contract.get("next_operator") == "Next"
        and record.get("oracle_init_operator_path") == contract.get("oracle_init_operator_path")
        and record.get("oracle_next_operator_path") == contract.get("oracle_next_operator_path")
    )

    required_actions = interface.get("interface", {}).get("actions", [])
    reachability = smoke.get("required_action_reachability", {})
    observed_counts = reachability.get("observed_counts", {})
    action_ok = (
        reachability.get("passed") is True
        and set(reachability.get("required_actions", [])) == set(required_actions)
        and all(observed_counts.get(name, 0) > 0 for name in required_actions)
    )
    positive_trace_ok, positive_trace_evidence = validate_positive_trace_basis(
        task_id,
        paths["positive_traces"],
        required_actions,
    )
    negative_trace_ok, negative_trace_evidence = validate_negative_trace_basis(
        task_id,
        paths["negative_traces"],
        paths["positive_traces"],
        required_actions,
    )
    trace_corpus = load_yaml(paths["trace_corpus"])
    trace_replay = load_json(paths["trace_replay"])
    witnesses = trace_corpus.get("witnesses", [])
    replay_records = trace_replay.get("records", {})
    replay_inputs = trace_replay.get("inputs", {})
    trace_replay_ok = (
        trace_corpus.get("task_id") == task_id
        and trace_replay.get("task_id") == task_id
        and len(witnesses) == 40
        and sum(item.get("kind") == "positive" for item in witnesses) == 20
        and sum(item.get("kind") == "negative" for item in witnesses) == 20
        and len(replay_records) == 40
        and all(
            item.get("machine_validated") is True
            and item.get("audit_result_digest")
            == replay_records.get(item.get("witness_id"), {}).get("result_digest")
            and replay_records.get(item.get("witness_id"), {}).get("validated") is True
            for item in witnesses
        )
        and trace_replay.get("summary")
        == {
            "failed": [],
            "negative": 20,
            "positive": 20,
            "traces": 40,
            "validated": 40,
        }
        and replay_inputs.get("source_sha256") == record.get("source_sha256")
        and replay_inputs.get("semantic_small_config_sha256") == sha256(paths["config"])
        and replay_inputs.get("exact_source_identity_sha256") == sha256(paths["identity"])
        and replay_inputs.get("positive_trace_basis_sha256")
        == sha256(paths["positive_traces"])
        and replay_inputs.get("negative_trace_basis_sha256")
        == sha256(paths["negative_traces"])
        and trace_replay.get("execution", {}).get("network") == "none"
        and trace_replay.get("execution", {}).get("tla_tools_sha256")
        == "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
    )

    assertions = properties.get("embedded_assertions", {})
    audited_assertions = assertions.get("reachable", []) + assertions.get("rejected", [])
    covered_assertions = assertion_coverage.get("assertions", [])
    covered_keys = {
        (item.get("module"), item.get("line"), item.get("predicate"))
        for item in covered_assertions
        if isinstance(item.get("coverage_count"), int) and item["coverage_count"] > 0
    }
    audited_keys = {
        (item.get("module"), item.get("line"), item.get("predicate"))
        for item in audited_assertions
    }
    assertion_evidence_ok = (
        assertion_coverage.get("task_id") == task_id
        and assertion_coverage.get("execution", {}).get("complete_exhaustive_search") is True
        and assertion_coverage.get("source", {}).get("sha256") == record.get("source_sha256")
        and assertion_coverage.get("config", {}).get("sha256") == record.get("config_sha256")
        and covered_keys == audited_keys
        and bool(audited_keys)
    )
    reachable_assertions = covered_assertions if assertion_evidence_ok else assertions.get("reachable", [])
    rejected_assertions = [] if assertion_evidence_ok else assertions.get("rejected", [])
    assertion_total = len(reachable_assertions) + len(rejected_assertions)
    if assertion_total == 0:
        safety_state = "missing"
        safety_reason = "no source-grounded hidden safety check was found"
    elif rejected_assertions:
        safety_state = "partial"
        safety_reason = "not every upstream embedded safety assertion has reachability evidence"
    else:
        safety_state = "partial"
        safety_reason = (
            "all upstream assertions are reached, but no candidate-facing hidden-safety "
            "binding is validated"
        )

    root_file = next(item for item in verified_files if item["role"] == "root")
    root_text = (ROOT / root_file["path"]).read_text(encoding="utf-8")
    fairness = sorted(set(re.findall(r"\b(?:WF|SF)_[A-Za-z0-9_]*\([^\n]+", root_text)))
    liveness_operators = sorted(
        match.group(1)
        for match in re.finditer(
            r"(?m)^([A-Za-z][A-Za-z0-9_]*)\s*==[^\n]*(?:<>|~>)", root_text
        )
    )
    configured_properties = [
        item["name"]
        for config in properties.get("configs", [])
        for item in config.get("configured", [])
        if item.get("kind") == "property"
    ]
    liveness_applicable = bool(fairness or liveness_operators)
    liveness_audit = load_json(paths["liveness_audit"])
    liveness_refs_ok = True
    for name, ref in liveness_audit.get("provenance", {}).items():
        if name == "toolchain":
            continue
        relative = ref.get("path")
        expected_hash = ref.get("sha256")
        local = ROOT / relative if isinstance(relative, str) else None
        if (
            local is None
            or not local.is_file()
            or not isinstance(expected_hash, str)
            or sha256(local) != expected_hash
        ):
            liveness_refs_ok = False
            break
    liveness_cases = liveness_audit.get("cases", [])
    liveness_audit_ok = (
        liveness_audit.get("task_id") == task_id
        and liveness_audit.get("diagnostic_only") is True
        and liveness_audit.get("official_pass", "missing") is None
        and liveness_refs_ok
        and liveness_audit.get("provenance", {}).get("toolchain", {}).get(
            "tla_tools_sha256"
        )
        == "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
        and liveness_audit.get("policy", {}).get("transition_relation_changed")
        is False
        and liveness_audit.get("policy", {}).get("finite_scope_changed") is False
        and liveness_audit.get("policy", {}).get("fairness_variants_only") is True
        and len(liveness_cases) == 4
        and all(item.get("passed") is True for item in liveness_cases)
        and sum(item.get("verdict") == "pass" for item in liveness_cases) == 1
        and sum(
            item.get("verdict") == "temporal_counterexample"
            and item.get("counterexample_kind") == "lasso"
            for item in liveness_cases
        )
        == 3
    )
    robustness = load_json(paths["robustness"])
    robustness_refs_ok = True
    for ref in robustness.get("provenance", {}).values():
        relative = ref.get("path")
        expected_hash = ref.get("sha256")
        local = ROOT / relative if isinstance(relative, str) else None
        if (
            local is None
            or not local.is_file()
            or not isinstance(expected_hash, str)
            or sha256(local) != expected_hash
        ):
            robustness_refs_ok = False
            break
    permutation_ok = (
        robustness.get("task_id") == task_id
        and robustness.get("diagnostic_only") is True
        and robustness.get("official_pass", "missing") is None
        and robustness_refs_ok
        and robustness.get("claims", {}).get(
            "bounded_slot_permutation_automorphism"
        )
        is True
        and robustness.get("claims", {}).get("full_robustness_gate") is False
        and set(robustness.get("checks", {}).values()) == {"pass"}
        and robustness.get("proof", {}).get("state_count") == 4904
        and robustness.get("proof", {}).get("edge_count") == 9024
    )
    checks = {
        "pinned_source_and_license": check(
            "pass" if pinned_ok else "missing",
            {"commit": commit, "verified_files": verified_files, "license": source.get("license")},
            None if pinned_ok else "a full commit pin and one verified license file are required",
        ),
        "exact_finite_config": check(
            "pass" if exact_config_ok else "missing",
            {"config": evidence_ref(identity_config), "upstream_path": record.get("config_upstream_path")},
            None if exact_config_ok else "the exact imported config is not bound",
        ),
        "observable_state_binding": check(
            "pass" if observable_ok else "missing",
            {
                "interface": evidence_ref(paths["interface"]),
                "constants": sorted(expected_constants),
                "variables": sorted(expected_variables),
            },
            None if observable_ok else "interface, contract, and identity symbols differ",
        ),
        "init_next_binding": check(
            "pass" if init_next_ok else "missing",
            {
                "init": record.get("oracle_init_operator_path"),
                "next": record.get("oracle_next_operator_path"),
                "contract": evidence_ref(paths["contract"]),
            },
            None if init_next_ok else "Init or Next binding differs",
        ),
        "constants_substitutions_and_constraints": check(
            "pass" if scope_ok else "missing",
            {"promoted_config": evidence_ref(paths["config"]), "constants": sorted(expected_constants)},
            None if scope_ok else "promoted finite scope differs from exact identity scope",
        ),
        "exact_identity_both_directions": check(
            "pass",
            {"report": evidence_ref(paths["identity"]), "directions": record["directions"]},
        ),
        "required_action_reachability": check(
            "pass" if action_ok else "missing",
            {"report": evidence_ref(paths["smoke"]), "observed_counts": observed_counts},
            None if action_ok else "one or more required source actions were not observed",
        ),
        "positive_and_negative_trace_discrimination": check(
            "pass" if positive_trace_ok and negative_trace_ok and trace_replay_ok else (
                "partial" if positive_trace_ok or negative_trace_ok else "missing"
            ),
            {
                "positive_trace_corpus": positive_trace_evidence,
                "negative_trace_corpus": negative_trace_evidence,
                "candidate_replay_binding": {
                    "corpus": evidence_ref(paths["trace_corpus"]),
                    "audit": evidence_ref(paths["trace_replay"]),
                    "positive_admitted": trace_replay.get("summary", {}).get("positive")
                    if trace_replay_ok
                    else None,
                    "negative_rejected": trace_replay.get("summary", {}).get("negative")
                    if trace_replay_ok
                    else None,
                },
            },
            (
                None
                if positive_trace_ok and negative_trace_ok and trace_replay_ok
                else "both trace corpora and the exact candidate-facing replay must validate"
            ),
        ),
        "protocol_mutant_discrimination": check(
            "missing",
            {"retained_mutants": [], "machine_distinguishing_witnesses": []},
            "no source-derived mutant suite with machine distinguishing witnesses is bound",
        ),
        "hidden_safety_properties": check(
            safety_state,
            {
                "audit": evidence_ref(paths["property_audit"]),
                "unchanged_source_run": evidence_ref(paths["assertion_coverage"]),
                "reachable_assertions": reachable_assertions,
                "assertions_without_reachability_evidence": rejected_assertions,
                "upstream_assertion_check": (
                    "pass" if assertion_evidence_ok else "incomplete"
                ),
                "candidate_evaluator_binding": None,
            },
            safety_reason,
        ),
        "liveness_and_fairness_when_applicable": check(
            "pass" if liveness_applicable and liveness_audit_ok else (
                "missing" if liveness_applicable else "not_applicable"
            ),
            {
                "fairness_expressions": fairness,
                "liveness_operators": liveness_operators,
                "configured_liveness_properties": configured_properties,
                "candidate_fairness_audit": evidence_ref(paths["liveness_audit"]),
                "cases": [
                    {
                        key: item.get(key)
                        for key in (
                            "case_id",
                            "specification",
                            "fairness",
                            "expected",
                            "verdict",
                            "counterexample_kind",
                        )
                    }
                    for item in liveness_cases
                ],
            },
            None if not liveness_applicable or liveness_audit_ok else (
                "the source has liveness syntax, but its candidate-facing fairness "
                "audit is incomplete"
            ),
        ),
        "constant_and_permutation_robustness": check(
            "partial" if permutation_ok else "missing",
            {
                "robustness_audit": evidence_ref(paths["robustness"]),
                "validated_alternate_source_configs": [],
                "validated_permutations": (
                    ["buffer_slot_1_2_action_preserving_graph_automorphism"]
                    if permutation_ok
                    else []
                ),
                "proof": robustness.get("proof", {}),
            },
            (
                "the exact slot permutation is validated, but no alternate upstream "
                "constant assignment or finite configuration is available"
                if permutation_ok
                else "no bounded robustness evidence is validated"
            ),
        ),
    }
    missing = [name for name, value in checks.items() if value["state"] not in {"pass", "not_applicable"}]
    return {
        "schema_version": "1.0",
        "artifact_kind": "calibration_evidence_dossier",
        "generation": {
            "mode": "mechanical_source_evidence_join_v1",
            "generator": GENERATOR,
            "creates_protocol_semantics": False,
            "creates_properties_or_scopes": False,
            "diagnostic_only": True,
        },
        "task_id": task_id,
        "checks": checks,
        "summary": {
            "required_checks_complete": not missing,
            "missing_or_partial_checks": missing,
            "independent_reviews_complete": False,
            "eligible_for_accepted_calibration_decision": False,
            "official_pass": None,
        },
    }


def render(task_id: str) -> bytes:
    return yaml.safe_dump(build(task_id), sort_keys=False, width=100).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    destination = ROOT / "breadth-tasks" / args.task_id / "calibration-evidence.yaml"
    content = render(args.task_id)
    if args.check:
        if not destination.is_file() or destination.read_bytes() != content:
            raise SystemExit(f"stale calibration evidence: {destination.relative_to(ROOT)}")
        return 0
    destination.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
