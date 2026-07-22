#!/usr/bin/env python3
"""Join fail-closed calibration evidence for synchronous termination."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "synchronous-termination-abstraction"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
OUTPUT = PACKAGE / "calibration-evidence.yaml"
GENERATOR = ROOT / "scripts/build_synchronous_termination_calibration_evidence.py"
IDENTITY = PACKAGE / "exact-source-identity.json"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
INTERFACE = PACKAGE / "observable-interface.yaml"
CONTRACT = PACKAGE / "semantic-contract.yaml"
CONFIG = PACKAGE / "semantic-small.cfg"
ACTION = PACKAGE / "action-reachability.json"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
MUTANTS = PACKAGE / "source-mutant-suite.json"
PROPERTIES = PACKAGE / "candidate-property-robustness-audit.json"
TRACE_CORPUS = PACKAGE / "trace-corpus.yaml"
TRACE_REPLAY = PACKAGE / "trace-replay-audit.json"
DECISIONS = ROOT / "registry/calibration-decisions.yaml"
EXPECTED_DIRECTIONS = {
    "candidate_behavior_in_oracle",
    "oracle_behavior_in_candidate",
}


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a mapping")
    return value


def load_json(path: Path) -> dict[str, Any]:
    return mapping(json.loads(path.read_text(encoding="utf-8")), path.name)


def load_yaml(path: Path) -> dict[str, Any]:
    return mapping(yaml.safe_load(path.read_text(encoding="utf-8")), path.name)


def evidence_ref(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def validate_reference(reference: dict[str, Any], label: str) -> None:
    raw = reference.get("path")
    expected = reference.get("sha256")
    if not isinstance(raw, str) or not isinstance(expected, str):
        raise ValueError(f"{label} lacks path/hash provenance")
    normalized = PurePosixPath(raw)
    if normalized.is_absolute() or ".." in normalized.parts or normalized.as_posix() != raw:
        raise ValueError(f"{label} has an unsafe path")
    path = ROOT / raw
    if not path.is_file() or path.is_symlink() or sha256(path) != expected:
        raise ValueError(f"{label} provenance hash differs")


def validate_artifact_header(value: dict[str, Any], label: str) -> None:
    if value.get("task_id") != TASK_ID:
        raise ValueError(f"{label} has the wrong task id")
    if value.get("diagnostic_only") is not True:
        raise ValueError(f"{label} is not diagnostic-only evidence")
    if value.get("official_pass", "missing") is not None:
        raise ValueError(f"{label} makes an official-pass claim")


def exact_identity_record(report: dict[str, Any]) -> dict[str, Any]:
    if report.get("diagnostic_only") is not True or report.get("official_pass", "missing") is not None:
        raise ValueError("exact identity report is not frozen diagnostic evidence")
    tasks = report.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact identity report must contain one task")
    record = mapping(tasks[0], "exact identity task")
    directions = record.get("directions")
    if (
        record.get("task_id") != TASK_ID
        or record.get("classification") != "pass"
        or record.get("semantic_pass") is not True
        or record.get("semantic_equivalence_assessed") is not True
        or not isinstance(directions, dict)
        or set(directions) != EXPECTED_DIRECTIONS
        or any(value.get("verdict") != "pass" for value in directions.values())
    ):
        raise ValueError("bidirectional exact identity did not pass")
    for direction in directions.values():
        for field in ("states_generated", "distinct_states", "depth"):
            if not isinstance(direction.get(field), int) or direction[field] < 0:
                raise ValueError("exact identity has invalid finite counts")
    return record


def validate_trace_bases(
    positive: dict[str, Any], negative: dict[str, Any], identity: dict[str, Any]
) -> dict[str, Any]:
    validate_artifact_header(positive, "positive trace basis")
    validate_artifact_header(negative, "negative trace basis")
    exhaustion = mapping(positive.get("exhaustion"), "positive exhaustion")
    graph = mapping(positive.get("projected_graph"), "positive projected graph")
    coverage = mapping(positive.get("positive_trace_coverage"), "positive coverage")
    negative_coverage = mapping(negative.get("coverage"), "negative coverage")
    actions = set(graph.get("actions", []))
    variables = positive.get("projection", {}).get("variables")
    if (
        exhaustion.get("states_left_on_queue") != 0
        or exhaustion.get("distinct_raw_states") != 129
        or len(graph.get("states", [])) != 129
        or len(graph.get("edges", [])) != 1025
        or actions != {"DetectTermination", "Terminate", "Wakeup"}
        or variables != identity.get("variables")
        or coverage.get("trace_count") != len(positive.get("positive_traces", []))
        or coverage.get("trace_count") != 20
        or coverage.get("all_projected_actions_covered") is not True
        or set(coverage.get("actions", [])) != actions
        or negative_coverage.get("trace_count") != len(negative.get("negative_traces", []))
        or negative_coverage.get("trace_count") != 20
        or negative_coverage.get("all_projected_actions_distinguished") is not True
        or set(negative_coverage.get("actions", [])) != actions
        or positive.get("claims", {}).get("machine_extracted_from_exhausted_oracle_graph") is not True
        or negative.get("claims", {}).get("each_designated_step_is_absent_from_exact_graph") is not True
    ):
        raise ValueError("positive/negative trace evidence is incomplete")
    validate_reference(negative["provenance"]["positive_trace_basis"], "negative positive-basis reference")
    return {
        "positive_trace_count": 20,
        "negative_trace_count": 20,
        "covered_actions": sorted(actions),
        "state_count": 129,
        "edge_count": 1025,
        "full_state_projection": True,
    }


def validate_action(action: dict[str, Any], positive: dict[str, Any]) -> dict[str, Any]:
    validate_artifact_header(action, "action reachability")
    coverage = mapping(action.get("coverage"), "action coverage")
    source_actions = action.get("source_actions")
    if (
        not isinstance(source_actions, list)
        or coverage.get("every_required_action_reachable") is not True
        or coverage.get("every_reachable_action_has_positive_trace") is not True
        or coverage.get("unreachable_actions") != []
        or {item.get("name") for item in source_actions} != set(positive["projected_graph"]["actions"])
        or any(not item.get("positive_trace_ids") for item in source_actions)
    ):
        raise ValueError("required action reachability is incomplete")
    for reference in action.get("provenance", {}).values():
        if isinstance(reference, dict) and "path" in reference:
            validate_reference(reference, "action provenance")
    return {
        "actions": sorted(item["name"] for item in source_actions),
        "projected_edge_counts": {
            item["name"]: item["projected_edge_count"] for item in source_actions
        },
    }


def validate_mutants(suite: dict[str, Any]) -> dict[str, Any]:
    validate_artifact_header(suite, "mutant suite")
    mutants = suite.get("mutants")
    generation = mapping(suite.get("generation"), "mutant generation")
    claims = mapping(suite.get("claims"), "mutant claims")
    if (
        not isinstance(mutants, list)
        or len(mutants) != generation.get("retained_mutants")
        or len(mutants) != 12
        or generation.get("mutated_sources_persisted") is not False
        or generation.get("invented_protocol_semantics") is not False
        or generation.get("invented_finite_scope") is not False
        or claims.get("all_retained_mutants_have_machine_generated_edge_witnesses") is not True
        or claims.get("all_retained_mutants_non_equivalent_in_bounded_projection") is not True
        or claims.get("all_retained_mutants_ran_under_unchanged_upstream_config") is not True
    ):
        raise ValueError("mutant suite is incomplete")
    directions: Counter[str] = Counter()
    types: Counter[str] = Counter()
    witnesses = []
    for mutant in mutants:
        witness = mapping(mutant.get("distinguishing_witness"), "mutant witness")
        difference = mapping(witness.get("designated_difference"), "mutant difference")
        steps = witness.get("trace", {}).get("steps")
        if (
            difference.get("kind") != "edge"
            or difference.get("present_in_exact") == difference.get("present_in_mutant")
            or not isinstance(steps, list)
            or not steps
            or not isinstance(difference.get("step_index"), int)
            or difference["step_index"] >= len(steps)
        ):
            raise ValueError("mutant lacks a machine edge witness")
        designated = steps[difference["step_index"]]
        if any(designated.get(key) != difference.get(key) for key in ("from_state_id", "action", "to_state_id")):
            raise ValueError("mutant designated edge differs from its trace")
        directions[witness["direction"]] += 1
        types[mutant["mutation"]["type"]] += 1
        witnesses.append(
            {
                "mutant_id": mutant["mutant_id"],
                "mutation_id": mutant["mutation"]["mutation_id"],
                "direction": witness["direction"],
                "action": difference["action"],
                "step_count": len(steps),
            }
        )
    provenance = suite["provenance"]
    for path_key, hash_key in (
        ("source_path", "source_sha256"),
        ("semantic_contract_path", "semantic_contract_sha256"),
        ("generator_path", "generator_sha256"),
    ):
        validate_reference(
            {"path": provenance[path_key], "sha256": provenance[hash_key]},
            "mutant provenance",
        )
    return {
        "retained_mutant_count": 12,
        "mutation_type_counts": dict(sorted(types.items())),
        "witness_direction_counts": dict(sorted(directions.items())),
        "machine_distinguishing_witnesses": witnesses,
        "mutated_sources_persisted": False,
    }


def validate_properties(audit: dict[str, Any]) -> dict[str, Any]:
    validate_artifact_header(audit, "property/robustness audit")
    configured = mapping(audit.get("configured_candidate"), "configured candidate")
    source, candidate = configured.get("source"), configured.get("candidate")
    permutation = mapping(
        audit.get("participant_permutation_robustness"), "participant robustness"
    )
    fairness = mapping(audit.get("fairness_discrimination"), "fairness discrimination")
    if (
        not isinstance(source, dict)
        or source != candidate
        or configured.get("source_candidate_result_match") is not True
        or configured.get("source_candidate_projected_graph_match") is not True
        or configured.get("safety_gate") != "pass"
        or configured.get("liveness_under_configured_fairness_gate") != "pass"
        or source.get("configured_safety_verdict") != "pass"
        or source.get("configured_liveness_verdict") != "pass"
    ):
        raise ValueError("configured candidate safety/liveness evidence differs from source")
    if (
        fairness.get("state") != "unsupported"
        or fairness.get("calibration_fairness_discrimination_gate") != "not_satisfied"
        or fairness.get("invented_unfair_predicate_or_config") is not False
        or audit.get("claims", {}).get("fairness_discrimination_proved") is not False
    ):
        raise ValueError("fairness evidence does not fail closed")
    generators = permutation.get("generator_transpositions")
    if (
        permutation.get("bounded_participant_permutation_robustness") != "pass"
        or permutation.get("all_generator_automorphisms_pass") is not True
        or permutation.get("unbounded_or_cross_scope_robustness") is not None
        or not isinstance(generators, list)
        or len(generators) != 6
        or any(
            not all(
                item.get(field) is True
                for field in (
                    "state_bijection",
                    "initial_state_set_preserved",
                    "labelled_edge_set_preserved",
                )
            )
            for item in generators
        )
    ):
        raise ValueError("participant robustness evidence is incomplete or overclaims scope")
    for section in audit.get("inputs", {}).values():
        if isinstance(section, dict) and "path" in section:
            validate_reference(section, "property input")
    generator = audit.get("generation", {}).get("generator")
    validate_reference(generator, "property generator")
    return {
        "configured_safety": {
            "invariants": source["configured_invariant_coverage"],
            "source_candidate_match": True,
        },
        "configured_liveness": {
            "properties": source["configured_temporal_properties_checked"],
            "source_fairness": configured["configured_fairness"],
            "verdict": "pass",
        },
        "fairness_discrimination": {
            "state": "unsupported",
            "reason": fairness["reason"],
        },
        "participant_permutation": {
            "state": "pass",
            "scope": permutation["scope"],
            "generator_count": 6,
            "generated_group": permutation["generated_group"],
        },
        "alternate_scope_robustness": {
            "state": "unsupported",
            "reason": "The pinned source package contains only the unchanged N=7 finite configuration.",
        },
    }


def validate_optional_replay() -> dict[str, Any]:
    present = (TRACE_CORPUS.is_file(), TRACE_REPLAY.is_file())
    if present == (False, False):
        return {
            "state": "pending",
            "reason": "candidate trace corpus and replay audit do not exist",
        }
    if present == (True, False):
        return {
            "state": "pending",
            "reason": "candidate trace corpus exists, but its replay audit is pending",
        }
    if present == (False, True):
        raise ValueError("candidate trace replay audit exists without its corpus")
    corpus, audit = load_yaml(TRACE_CORPUS), load_json(TRACE_REPLAY)
    if corpus.get("task_id") != TASK_ID:
        raise ValueError("trace corpus has the wrong task id")
    validate_artifact_header(audit, "trace replay audit")
    witnesses, records, summary = corpus.get("witnesses"), audit.get("records"), audit.get("summary")
    if not isinstance(witnesses, list) or not isinstance(records, dict) or not isinstance(summary, dict):
        raise ValueError("trace replay evidence is malformed")
    kinds = Counter(item.get("kind") for item in witnesses)
    if (
        kinds != {"positive": 20, "negative": 20}
        or summary.get("positive") != 20
        or summary.get("negative") != 20
        or summary.get("validated") != 40
        or summary.get("failed") != []
        or set(records) != {item.get("witness_id") for item in witnesses}
        or any(record.get("validated") is not True or record.get("timed_out") is not False for record in records.values())
        or any(record.get("trace_completed") is not (record.get("kind") == "positive") for record in records.values())
    ):
        raise ValueError("candidate trace replay does not admit/reject the full corpus")
    return {
        "state": "pass",
        "corpus": evidence_ref(TRACE_CORPUS),
        "audit": evidence_ref(TRACE_REPLAY),
        "positive_admitted": 20,
        "negative_rejected": 20,
    }


def check(state: str, evidence: dict[str, Any], reason: str | None = None) -> dict[str, Any]:
    value: dict[str, Any] = {"state": state, "evidence": evidence}
    if reason is not None:
        value["reason"] = reason
    return value


def build() -> dict[str, Any]:
    identity_report = load_json(IDENTITY)
    identity = exact_identity_record(identity_report)
    dossier = load_yaml(DOSSIER)
    interface = load_yaml(INTERFACE)
    contract = load_yaml(CONTRACT)
    action = load_json(ACTION)
    positive = load_json(POSITIVE)
    negative = load_json(NEGATIVE)
    mutants = load_json(MUTANTS)
    properties = load_json(PROPERTIES)
    policy = load_yaml(DECISIONS)

    if dossier.get("task_id") != TASK_ID or dossier.get("claims", {}).get("bounded_bidirectional_equivalence") is not True:
        raise ValueError("finite evaluation dossier is not exact identity evidence")
    validate_reference(dossier["evidence"]["gold_report"], "dossier identity")
    for artifact in dossier.get("upstream", {}).get("artifact_files", []):
        validate_reference(artifact, "pinned upstream artifact")
    if interface.get("task_id") != TASK_ID or interface.get("interface", {}).get("variables") != identity["variables"]:
        raise ValueError("observable interface differs from exact identity")
    if set(interface.get("interface", {}).get("constants", [])) != set(identity["constants"]):
        raise ValueError("observable constants differ from exact identity")
    if contract.get("oracle_init_operator_path", [contract.get("init_operator")]) != identity["oracle_init_operator_path"]:
        raise ValueError("Init binding differs from exact identity")
    if contract.get("oracle_next_operator_path", [contract.get("next_operator")]) != identity["oracle_next_operator_path"]:
        raise ValueError("Next binding differs from exact identity")
    scope = mapping(identity.get("scope"), "exact identity scope")
    expected_config = scope["constants_only"].encode() + b"\n"
    if CONFIG.read_bytes() != expected_config:
        raise ValueError("promoted finite scope differs from exact identity")

    trace_basis = validate_trace_bases(positive, negative, identity)
    action_evidence = validate_action(action, positive)
    mutant_evidence = validate_mutants(mutants)
    property_evidence = validate_properties(properties)
    replay = validate_optional_replay()

    trace_state = "pass" if replay["state"] == "pass" else "partial"
    checks = {
        "pinned_source_and_license": check(
            "pass",
            {
                "finite_dossier": evidence_ref(DOSSIER),
                "repository": dossier["upstream"]["repository"],
                "commit": dossier["upstream"]["commit"],
                "verified_files": dossier["upstream"]["artifact_files"],
            },
        ),
        "exact_finite_config": check(
            "pass",
            {"config": evidence_ref(CONFIG), "scope": scope["constants_only"]},
        ),
        "observable_state_binding": check(
            "pass",
            {
                "interface": evidence_ref(INTERFACE),
                "constants": list(identity["constants"]),
                "variables": identity["variables"],
            },
        ),
        "init_next_binding": check(
            "pass",
            {
                "contract": evidence_ref(CONTRACT),
                "init": identity["oracle_init_operator_path"],
                "next": identity["oracle_next_operator_path"],
            },
        ),
        "constants_substitutions_and_constraints": check(
            "pass", {"promoted_config": evidence_ref(CONFIG), "constants": list(identity["constants"])}
        ),
        "exact_identity_both_directions": check(
            "pass", {"report": evidence_ref(IDENTITY), "directions": identity["directions"]}
        ),
        "required_action_reachability": check(
            "pass", {"report": evidence_ref(ACTION), **action_evidence}
        ),
        "positive_and_negative_trace_discrimination": check(
            trace_state,
            {
                "positive_basis": evidence_ref(POSITIVE),
                "negative_basis": evidence_ref(NEGATIVE),
                "oracle_trace_basis": trace_basis,
                "candidate_replay": replay,
            },
            None if trace_state == "pass" else "oracle traces are validated, but candidate replay is pending",
        ),
        "protocol_mutant_discrimination": check(
            "pass", {"suite": evidence_ref(MUTANTS), **mutant_evidence}
        ),
        "hidden_safety_properties": check(
            "pass",
            {"audit": evidence_ref(PROPERTIES), **property_evidence["configured_safety"]},
        ),
        "liveness_and_fairness_when_applicable": check(
            "partial",
            {
                "audit": evidence_ref(PROPERTIES),
                "configured_liveness": property_evidence["configured_liveness"],
                "fairness_discrimination": property_evidence["fairness_discrimination"],
            },
            "configured liveness passes, but the pinned source provides no unfair discrimination case",
        ),
        "constant_and_permutation_robustness": check(
            "partial",
            {
                "audit": evidence_ref(PROPERTIES),
                "participant_permutation": property_evidence["participant_permutation"],
                "alternate_scope": property_evidence["alternate_scope_robustness"],
            },
            "N=7 participant permutations pass, but no alternate upstream finite scope exists",
        ),
    }
    required = policy.get("required_checks")
    if not isinstance(required, list) or set(required) != set(checks):
        raise ValueError("calibration decision policy and dossier checks differ")
    incomplete = sorted(name for name, value in checks.items() if value["state"] != "pass")
    blockers = [
        *[f"required_check_incomplete:{name}" for name in incomplete],
        "independent_reviews_missing:2",
        "calibration_decision_missing",
    ]
    return {
        "schema_version": "1.0",
        "artifact_kind": "calibration_evidence_dossier",
        "generation": {
            "mode": "mechanical_source_evidence_join_v1",
            "generator": evidence_ref(GENERATOR),
            "creates_protocol_semantics": False,
            "creates_properties_or_scopes": False,
            "diagnostic_only": True,
        },
        "task_id": TASK_ID,
        "checks": checks,
        "reviews": {
            "required": 2,
            "completed": 0,
            "state": "missing",
        },
        "summary": {
            "required_check_count": len(required),
            "passed_check_count": len(required) - len(incomplete),
            "incomplete_checks": incomplete,
            "required_checks_complete": False,
            "independent_reviews_complete": False,
            "calibration_accepted": False,
            "eligible_for_accepted_calibration_decision": False,
            "official_pass": None,
            "blockers": blockers,
        },
    }


def rendered() -> bytes:
    return yaml.safe_dump(build(), sort_keys=False, allow_unicode=True).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = rendered()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale calibration evidence: {OUTPUT.relative_to(ROOT)}")
        return 0
    OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
