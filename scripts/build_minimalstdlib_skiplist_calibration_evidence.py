#!/usr/bin/env python3
"""Join and validate committed calibration evidence for the minimalstdlib skip list.

This script creates no protocol transition, property, finite scope, mutant, or
review decision. It fails closed when any pinned input, raw record, or expected
cross-artifact relation differs.
"""

from __future__ import annotations

import argparse
from collections import Counter
from functools import cache
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
OUTPUT = PACKAGE / "calibration-evidence.yaml"
GENERATOR = "scripts/build_minimalstdlib_skiplist_calibration_evidence.py"
TOOLS_VERSION = "1.7.4"
TOOLS_SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
IMAGE_ID = "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"
REACHABLE_ACTIONS = {
    "FindScanAssist", "FindScanNoAssist", "GcStep", "InsertFindMiss",
    "InsertFindReject", "InsertLink0Abort", "InsertLink0Fail",
    "InsertLink0Success", "InsertUpperFinish", "RemoveBottomRetryContinue",
    "RemoveBottomRetryRestart", "RemoveBottomSuccess", "RemoveFindHit",
    "RemoveFindMissOrSoftDeleted", "RemoveMarkProgress", "StartFind",
    "StartGc", "StartInsert", "StartRemove",
}
UNREACHABLE_ACTIONS = {"RemoveBottomStolenByOther", "RemoveMarkGotoRetry"}
MULTICONFIG_UNREACHABLE_ACTIONS = {"RemoveMarkGotoRetry"}
INVARIANTS = {
    "FullyUnlinkedSubsetRetired", "InterruptReentrancySafe",
    "StateConsistency", "TypeOK",
}
CONFIG_CASES = {
    "deadlock": ("LockfreeSkiplist_deadlock.cfg", 27609, 12487, 55),
    "interrupt_reentrancy": ("LockfreeSkiplist_interrupt_reentrancy.cfg", 3535357, 1011937, 54),
    "liveness": ("LockfreeSkiplist_liveness.cfg", 789, 469, 31),
    "remove_liveness": ("LockfreeSkiplist_remove_liveness.cfg", 19, 14, 11),
    "remove_mark_livelock": ("LockfreeSkiplist_remove_mark_livelock.cfg", 19, 14, 11),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


@cache
def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path}: expected JSON mapping")
    return value


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path}: expected YAML mapping")
    return value


def ref(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def checked_ref(value: dict[str, Any], label: str) -> Path:
    relative = value.get("path")
    expected = value.get("sha256")
    require(isinstance(relative, str) and isinstance(expected, str), f"{label}: malformed reference")
    path = (ROOT / relative).resolve()
    require(ROOT.resolve() in (path, *path.parents), f"{label}: path escapes repository")
    require(path.is_file(), f"{label}: referenced file is absent")
    require(sha256(path) == expected, f"{label}: referenced hash differs")
    return path


def exact_candidate(source: Path, identity_task: dict[str, Any]) -> bytes:
    blob = source.read_bytes()
    matches = list(re.finditer(rb"(?m)^-+ MODULE LockfreeSkiplist -+$", blob))
    require(len(matches) == 1, "source module header is not unique")
    match = matches[0]
    candidate = blob[:match.start()] + match.group(0).replace(
        b"LockfreeSkiplist", b"Solution", 1
    ) + blob[match.end():]
    require(hashlib.sha256(candidate).hexdigest() == identity_task["header_rename"]["candidate_sha256"],
            "derived header-only candidate hash differs")
    return candidate


def validate_manifest() -> tuple[dict[str, Any], dict[str, Any]]:
    path = PACKAGE / "breadth-task.yaml"
    manifest = load_yaml(path)
    require(manifest.get("task_id") == TASK_ID and manifest.get("domain") == "concurrent",
            "manifest task identity differs")
    require(manifest.get("source", {}).get("commit") == "2602e4eb394ce4644a4d50c786228a18ffe01a3b",
            "manifest commit differs")
    files = manifest.get("local_files")
    require(isinstance(files, list) and len(files) == 8, "manifest must pin eight upstream files")
    verified = []
    roles = Counter()
    for index, item in enumerate(files):
        local = item.get("local_path")
        require(isinstance(local, str), f"manifest file {index}: local path absent")
        full = (PACKAGE / local).resolve()
        require(PACKAGE.resolve() in (full, *full.parents) and full.is_file(),
                f"manifest file {index}: invalid local path")
        require(sha256(full) == item.get("sha256"), f"manifest file {index}: hash differs")
        roles[item.get("role")] += 1
        verified.append({"role": item.get("role"), **ref(full)})
    require(roles == Counter({"config": 5, "license": 1, "root": 1, "document": 1}),
            "manifest role inventory differs")
    license_info = manifest["source"]["license"]
    require(license_info == {
        "identifier": "BSD-3-Clause",
        "url": "https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/LICENSE",
        "upstream_path": "LICENSE",
    }, "license metadata differs")
    return manifest, {
        "manifest": ref(path), "commit": manifest["source"]["commit"],
        "verified_files": verified, "license": license_info,
    }


def validate_contract_interface() -> tuple[dict[str, Any], dict[str, Any]]:
    contract_path = PACKAGE / "semantic-contract.yaml"
    interface_path = PACKAGE / "observable-interface.yaml"
    prompt_path = PACKAGE / "prompt.md"
    contract = load_yaml(contract_path)
    interface = load_yaml(interface_path)
    require(contract.get("candidate_module") == "Solution" and contract.get("oracle_module") == "LockfreeSkiplist",
            "semantic contract modules differ")
    require(contract.get("init_operator") == "Init" and contract.get("next_operator") == "Next",
            "semantic entry points differ")
    public = interface.get("interface", {})
    require(public.get("constants") == contract.get("constants"), "interface constants differ from contract")
    require(public.get("variables") == contract.get("variables"), "interface variables differ from contract")
    evidence = interface.get("evidence_files", [])
    require(isinstance(evidence, list), "interface evidence list absent")
    for item in evidence:
        if item.get("role") == "observable_interface_section":
            prompt = prompt_path.read_text(encoding="utf-8")
            headings = list(re.finditer(r"(?m)^##[ \t]+(.+?)[ \t]*$", prompt))
            matches = [entry for entry in headings if entry.group(1) == "Observable Interface"]
            require(len(matches) == 1, "prompt Observable Interface section is not unique")
            later = [entry for entry in headings if entry.start() > matches[0].end()]
            end = later[0].start() if later else len(prompt)
            digest = hashlib.sha256(prompt[matches[0].end():end].encode()).hexdigest()
            require(item.get("path") == prompt_path.relative_to(ROOT).as_posix() and item.get("sha256") == digest,
                    "observable prompt section digest differs")
        else:
            checked_ref(item, f"observable interface {item.get('role')}")
    source_evidence = interface.get("symbol_evidence", [])
    for index, item in enumerate(source_evidence):
        checked_ref(item, f"interface symbol {index}")
    return contract, {
        "contract": ref(contract_path), "interface": ref(interface_path),
        "prompt": ref(prompt_path), "constants": contract["constants"],
        "variables": contract["variables"], "init": ["Init"], "next": ["Next"],
        "evidence_hashes_validated": True,
    }


def validate_exact_binding(manifest: dict[str, Any], contract: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    config = PACKAGE / "semantic-small.cfg"
    identity_path = PACKAGE / "exact-source-identity.json"
    dossier_path = PACKAGE / "finite-evaluation-dossier.yaml"
    source = PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla"
    identity = load_json(identity_path)
    tasks = identity.get("tasks")
    require(isinstance(tasks, list) and len(tasks) == 1, "identity must contain exactly one task")
    task = tasks[0]
    require(task.get("task_id") == TASK_ID and task.get("classification") == "pass"
            and task.get("semantic_pass") is True and task.get("semantic_equivalence_assessed") is True,
            "exact identity did not pass")
    require(task.get("source_sha256") == sha256(source), "identity source hash differs")
    source_config = PACKAGE / task["config_local_path"]
    require(source_config.is_file() and sha256(source_config) == task.get("config_sha256"),
            "identity source config hash differs")
    binding = task.get("config_binding_evidence", {})
    require(binding.get("source_sha256") == sha256(source)
            and binding.get("config_sha256") == sha256(source_config),
            "identity config binding hashes differ")
    for label in ("reachable_extends_modules", "scanned_local_modules"):
        records = binding.get(label, [])
        require(records and all(item.get("source_sha256") == sha256(source)
                                and (ROOT / item.get("source_path", "")).resolve() == source.resolve()
                                for item in records), f"identity {label} differs")
    closure = task.get("configured_spec_alias_evidence", {}).get("module_closure", [])
    require(closure and all(item.get("sha256") == sha256(source)
                            and (ROOT / item.get("local_path", "")).resolve() == source.resolve()
                            for item in closure), "identity module closure differs")
    require(task.get("constants") == contract.get("constants"), "identity constants differ")
    require(task.get("oracle_init_operator_path") == ["Init"] and task.get("oracle_next_operator_path") == ["Next"],
            "identity oracle entry points differ")
    require(task.get("candidate_init_operator_path") == ["Init"] and task.get("candidate_next_operator_path") == ["Next"],
            "identity candidate entry points differ")
    directions = task.get("directions", {})
    require(set(directions) == {"candidate_behavior_in_oracle", "oracle_behavior_in_candidate"},
            "identity direction inventory differs")
    for name, result in directions.items():
        require(result.get("verdict") == "pass" and result.get("distinct_states") == 12487
                and result.get("depth") == 55 and result.get("states_generated") == 40096,
                f"identity direction {name} differs")
    require(task.get("toolchain") == {"pinned": True, "sha256": TOOLS_SHA256, "version": TOOLS_VERSION},
            "identity toolchain differs")
    exact_candidate(source, task)
    dossier = load_yaml(dossier_path)
    require(dossier.get("task_id") == TASK_ID, "finite dossier identity differs")
    checked_ref(dossier["evidence"]["manifest"], "finite dossier manifest")
    checked_ref(dossier["evidence"]["semantic_contract"], "finite dossier contract")
    checked_ref(dossier["evidence"]["semantic_small_config"], "finite dossier config")
    checked_ref(dossier["evidence"]["gold_report"], "finite dossier identity")
    require(dossier["finite_scope"]["config_text_sha256"] == sha256(config), "finite dossier config hash differs")
    require(dossier["claims"] == {
        "bounded_bidirectional_equivalence": True,
        "unbounded_equivalence": False,
        "official_benchmark_pass": None,
    }, "finite dossier claims differ")
    for item in dossier["upstream"]["artifact_files"]:
        checked_ref(item, f"finite dossier upstream {item.get('role')}")
    require(dossier["upstream"]["commit"] == manifest["source"]["commit"], "dossier commit differs")
    return task, {
        "config": ref(config), "identity": ref(identity_path), "finite_dossier": ref(dossier_path),
        "directions": directions, "derived_candidate_sha256": hashlib.sha256(exact_candidate(source, task)).hexdigest(),
        "bounded_only": True,
    }


def validate_action_reachability() -> dict[str, Any]:
    path = PACKAGE / "action-reachability.json"
    audit = load_json(path)
    for label, value in audit.get("provenance", {}).items():
        if label != "toolchain":
            checked_ref(value, f"action reachability {label}")
    toolchain = audit["provenance"]["toolchain"]
    require(toolchain.get("docker_image_id") == IMAGE_ID and toolchain.get("tla_tools_sha256") == TOOLS_SHA256
            and toolchain.get("tla_tools_version") == TOOLS_VERSION, "action reachability toolchain differs")
    coverage = audit.get("coverage", {})
    require(set(coverage.get("reachable_actions", [])) == REACHABLE_ACTIONS,
            "reachable action set differs")
    require(set(coverage.get("unreachable_actions", [])) == UNREACHABLE_ACTIONS,
            "unreachable action set differs")
    require(coverage.get("source_disjunct_count") == 21 and coverage.get("reachable_disjunct_count") == 19
            and coverage.get("unreachable_disjunct_count") == 2
            and coverage.get("every_reachable_action_has_positive_trace") is True,
            "action coverage counts differ")
    graph = load_json(PACKAGE / "projected-trace-basis.json")["projected_graph"]
    edge_counts = Counter(item["action"] for item in graph["edges"])
    records = audit.get("source_actions", [])
    require(len(records) == 21 and {item["name"] for item in records} == REACHABLE_ACTIONS | UNREACHABLE_ACTIONS,
            "source action records differ")
    for item in records:
        expected = edge_counts[item["name"]]
        require(item["projected_edge_count"] == expected, f"action edge count differs: {item['name']}")
        require(item["reachable_in_exact_graph"] == (item["name"] in REACHABLE_ACTIONS),
                f"action reachability verdict differs: {item['name']}")
        require(bool(item["positive_trace_ids"]) == (item["name"] in REACHABLE_ACTIONS),
                f"action trace coverage differs: {item['name']}")
    reconciliation = audit["identity_reconciliation"]
    require(reconciliation.get("distinct_state_graph_identical") is True
            and reconciliation.get("exact_scope_identical") is True
            and reconciliation.get("identity_distinct_states") == 12487
            and reconciliation.get("identity_search_depth") == 55,
            "action graph reconciliation differs")
    return {"audit": ref(path), "reachable_actions": sorted(REACHABLE_ACTIONS),
            "unreachable_in_exact_scope": sorted(UNREACHABLE_ACTIONS),
            "source_disjunct_count": 21, "reachable_disjunct_count": 19}


def validate_multiconfig_action_reachability() -> dict[str, Any]:
    path = PACKAGE / "multi-config-action-reachability.json"
    audit = load_json(path)
    require(audit.get("task_id") == TASK_ID
            and audit.get("artifact_kind") == "unchanged_upstream_multiconfig_action_reachability"
            and audit.get("diagnostic_only") is True
            and audit.get("official_pass", "missing") is None,
            "multi-config action audit identity differs")
    for label in ("source", "manifest", "exact_identity", "exact_deadlock_action_reachability", "generator"):
        container = audit.get("generation", {}) if label == "generator" else audit.get("provenance", {})
        checked_ref(container[label], f"multi-config action {label}")
    require(audit.get("provenance", {}).get("docker_image_id") == IMAGE_ID
            and audit["provenance"].get("tla_tools_sha256") == TOOLS_SHA256
            and audit["provenance"].get("tla_tools_version") == TOOLS_VERSION,
            "multi-config action toolchain differs")
    expected_summary = {
        "every_required_action_reachable": False,
        "missing_action_count": 1,
        "missing_in_all_pinned_configs": sorted(MULTICONFIG_UNREACHABLE_ACTIONS),
        "missing_in_exact_deadlock_config": sorted(UNREACHABLE_ACTIONS),
        "pinned_config_count": 5,
        "reachable_action_count": 20,
        "recovered_by_other_pinned_configs": ["RemoveBottomStolenByOther"],
        "required_action_count": 21,
    }
    require(audit.get("summary") == expected_summary,
            "multi-config action summary differs")
    require(audit.get("calibration_eligibility") == {
        "accepted_calibration_eligible": False,
        "every_required_action_gate": "fail",
        "invented_scope_permitted": False,
        "reason": "RemoveMarkGotoRetry is unreachable in every unchanged upstream finite config",
        "replacement_or_upstream_fix_required": True,
    }, "multi-config action eligibility differs")
    cases = audit.get("cases", [])
    require(len(cases) == 5 and all(case.get("source") == case.get("candidate")
                                    and case.get("source_candidate_exact_match") is True
                                    and case.get("source", {}).get("complete_exhaustive_search") is True
                                    for case in cases),
            "multi-config source/candidate action runs differ")
    for case in cases:
        checked_ref(case["config"], f"multi-config action case {case.get('case_id')}")
    return {
        "audit": ref(path),
        "pinned_config_count": 5,
        "reachable_action_count": 20,
        "recovered_by_other_pinned_configs": ["RemoveBottomStolenByOther"],
        "missing_in_all_pinned_configs": sorted(MULTICONFIG_UNREACHABLE_ACTIONS),
        "source_candidate_action_counts_match": True,
        "all_ten_runs_exhausted": True,
        "invented_scope": False,
    }


def validate_trace_bases_and_replay() -> dict[str, Any]:
    positive = PACKAGE / "projected-trace-basis.json"
    negative = PACKAGE / "negative-trace-basis.json"
    positive_data = load_json(positive)
    negative_data = load_json(negative)
    graph = positive_data.get("projected_graph", {})
    raw_states = graph.get("states", [])
    raw_edges = graph.get("edges", [])
    states = {item["state_id"]: item["values"] for item in raw_states}
    initials = set(graph.get("initial_state_ids", []))
    edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in raw_edges}
    require(len(states) == len(raw_states) == 12487 and len(edges) == len(raw_edges) == 27608,
            "exact projected graph counts or uniqueness differ")
    require(set(graph.get("actions", [])) == REACHABLE_ACTIONS and len(initials) == 1,
            "exact projected graph action or initial inventory differs")
    exhaustion = positive_data.get("exhaustion", {})
    require(exhaustion == {"distinct_raw_states": 12487, "search_depth": 55,
                           "states_generated": 27609, "states_left_on_queue": 0},
            "positive basis was not exhausted with expected counts")
    for label, value in positive_data.get("provenance", {}).items():
        refs = value if label == "source_modules" else [value]
        for item in refs:
            if isinstance(item, dict) and "path" in item:
                checked_ref(item, f"positive trace provenance {label}")
    positive_traces = positive_data.get("positive_traces", [])
    require(len(positive_traces) == 20 and positive_data.get("trace_shortfall") == 0,
            "positive trace count differs")
    positive_covered: set[str] = set()
    for trace in positive_traces:
        steps = trace.get("steps", [])
        previous = trace.get("initial_state_id")
        require(previous in initials and steps and steps[0].get("from_state_id") == previous,
                f"positive trace start differs: {trace.get('trace_id')}")
        for step in steps:
            edge = (step.get("from_state_id"), step.get("action"), step.get("to_state_id"))
            require(step.get("from_state_id") == previous and edge in edges
                    and step.get("post") == states.get(step.get("to_state_id")),
                    f"positive trace edge differs: {trace.get('trace_id')}")
            positive_covered.add(step["action"])
            previous = step["to_state_id"]
    require(positive_covered == REACHABLE_ACTIONS
            and positive_data.get("positive_trace_coverage", {}).get("all_projected_actions_covered") is True,
            "positive traces do not cover every reachable action")
    for label, value in negative_data.get("provenance", {}).items():
        checked_ref(value, f"negative trace provenance {label}")
    negative_traces = negative_data.get("negative_traces", [])
    require(len(negative_traces) == 20, "negative trace count differs")
    negative_covered: set[str] = set()
    for trace in negative_traces:
        steps = trace.get("steps", [])
        rejection = trace.get("expected_rejection", {})
        index = rejection.get("step_index")
        previous = trace.get("initial_state_id")
        require(previous in initials and steps and index == len(steps) - 1,
                f"negative trace rejection index differs: {trace.get('trace_id')}")
        for offset, step in enumerate(steps):
            edge = (step.get("from_state_id"), step.get("action"), step.get("to_state_id"))
            require(step.get("from_state_id") == previous
                    and step.get("post") == states.get(step.get("to_state_id"))
                    and ((offset < index and edge in edges) or (offset == index and edge not in edges)),
                    f"negative trace edge differs: {trace.get('trace_id')}")
            previous = step["to_state_id"]
        final = steps[index]
        require((rejection.get("source_state_id"), rejection.get("action"),
                 rejection.get("invalid_target_state_id")) ==
                (final["from_state_id"], final["action"], final["to_state_id"]),
                f"negative designated edge differs: {trace.get('trace_id')}")
        negative_covered.add(final["action"])
    require(negative_covered == REACHABLE_ACTIONS
            and negative_data.get("coverage", {}).get("all_projected_actions_distinguished") is True,
            "negative traces do not distinguish every reachable action")
    pos = {"corpus": ref(positive), "trace_count": 20,
           "covered_actions": sorted(positive_covered), "state_count": len(states),
           "edge_count": len(edges), "all_references_hash_validated": True}
    neg = {"corpus": ref(negative), "trace_count": 20,
           "distinguished_actions": sorted(negative_covered),
           "all_references_hash_validated": True}
    audit_path = PACKAGE / "trace-replay-audit.json"
    corpus_path = PACKAGE / "trace-corpus.yaml"
    audit = load_json(audit_path)
    corpus = load_yaml(corpus_path)
    for name, input_path in {
        "source_sha256": PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla",
        "semantic_small_config_sha256": PACKAGE / "semantic-small.cfg",
        "exact_source_identity_sha256": PACKAGE / "exact-source-identity.json",
        "finite_evaluation_dossier_sha256": PACKAGE / "finite-evaluation-dossier.yaml",
        "positive_trace_basis_sha256": positive,
        "negative_trace_basis_sha256": negative,
    }.items():
        require(audit["inputs"].get(name) == sha256(input_path), f"replay input hash differs: {name}")
    require(audit["execution"].get("docker_image_id") == IMAGE_ID
            and audit["execution"].get("network") == "none"
            and audit["execution"].get("tla_tools_sha256") == TOOLS_SHA256,
            "trace replay execution pin differs")
    witnesses = corpus.get("witnesses", [])
    records = audit.get("records", {})
    require(len(witnesses) == 40 and len(records) == 40, "trace replay record count differs")
    positive_count = negative_count = 0
    for witness in witnesses:
        record = records.get(witness.get("witness_id"))
        require(isinstance(record, dict) and record.get("validated") is True and record.get("timed_out") is False,
                f"trace replay failed: {witness.get('witness_id')}")
        require(witness.get("machine_validated") is True
                and witness.get("audit_result_digest") == record.get("result_digest"),
                f"trace corpus audit binding differs: {witness.get('witness_id')}")
        raw = {key: value for key, value in record.items() if key != "result_digest"}
        digest = "sha256:" + hashlib.sha256(json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        require(record.get("result_digest") == digest, f"trace replay result digest differs: {witness.get('witness_id')}")
        is_positive = witness.get("kind") == "positive"
        require(record.get("kind") == witness.get("kind") and record.get("trace_completed") == is_positive,
                f"trace replay verdict differs: {witness.get('witness_id')}")
        require(all(set(step.get("pre", {})) == set(step.get("post", {})) == set(load_yaml(PACKAGE / "semantic-contract.yaml")["variables"])
                    for step in witness.get("steps", [])), "trace observable constraint is incomplete")
        positive_count += int(is_positive)
        negative_count += int(not is_positive)
    require((positive_count, negative_count) == (20, 20), "trace kind counts differ")
    require(audit.get("summary") == {"failed": [], "negative": 20, "positive": 20, "traces": 40, "validated": 40},
            "trace replay summary differs")
    require(audit.get("claims") == {"calibration_acceptance": None, "official_pass": None},
            "trace replay claims differ")
    return {"positive_basis": pos, "negative_basis": neg, "candidate_replay": {
        "corpus": ref(corpus_path), "audit": ref(audit_path),
        "positive_admitted": positive_count, "negative_rejected": negative_count,
        "all_record_digests_validated": True,
    }}


def validate_mutants() -> dict[str, Any]:
    path = PACKAGE / "source-mutant-suite.json"
    suite = load_json(path)
    provenance = suite.get("provenance", {})
    require(suite.get("task_id") == TASK_ID and suite.get("diagnostic_only") is True
            and suite.get("official_pass", "missing") is None, "mutant suite identity or claims differ")
    require(suite.get("generation", {}).get("method") ==
            "deterministic_single_token_or_operator_mutation_of_pinned_upstream_tla",
            "mutant method differs")
    require(suite["generation"].get("retained_mutants") == 12
            and suite["generation"].get("requested_retained_mutants") == 12
            and suite["generation"].get("mutated_sources_persisted") is False
            and suite["generation"].get("invented_protocol_transitions") is False
            and suite["generation"].get("invented_finite_scope") is False,
            "mutant generation claims differ")
    require(provenance.get("docker_image_id") == IMAGE_ID and provenance.get("tla_tools_sha256") == TOOLS_SHA256
            and provenance.get("tla_tools_version") == TOOLS_VERSION, "mutant toolchain differs")
    for key, hash_key in (("exact_projected_graph_path", "exact_projected_graph_sha256"),
                          ("source_path", "source_sha256")):
        checked_ref({"path": provenance[key], "sha256": provenance[hash_key]}, f"mutant {key}")
    generator = (ROOT / provenance["generator_path"]).resolve()
    shared = (ROOT / provenance["shared_graph_runner_path"]).resolve()
    require(generator.is_file() and shared.is_file(), "mutant generator reference is absent")
    contract = PACKAGE / "semantic-contract.yaml"
    config = PACKAGE / "semantic-small.cfg"
    require(provenance.get("semantic_contract_sha256") == sha256(contract), "mutant contract hash differs")
    require(suite["finite_scope"] == {"config_path": config.relative_to(ROOT).as_posix(),
                                      "config_sha256": sha256(config), "unchanged_from_exact_graph": True},
            "mutant finite scope differs")
    require(suite.get("limits", {}).get("fail_closed") is True and suite["limits"].get("network") == "none",
            "mutant execution limits differ")
    claims = suite.get("claims", {})
    require(claims == {"all_retained_mutants_exhausted": True,
                       "all_retained_mutants_non_equivalent_in_bounded_projection": True,
                       "every_designated_difference_machine_checked": True,
                       "official_benchmark_pass": None, "unbounded_non_equivalence": False},
            "mutant claims differ")
    exact = load_json(PACKAGE / "projected-trace-basis.json")["projected_graph"]
    exact_edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in exact["edges"]}
    exact_initials = set(exact["initial_state_ids"])
    types: Counter[str] = Counter()
    directions: Counter[str] = Counter()
    records = []
    ids: set[str] = set()
    hashes: set[str] = set()
    mutants = suite.get("mutants", [])
    require(isinstance(mutants, list) and len(mutants) == 12, "retained mutant count differs")
    for index, mutant in enumerate(mutants, start=1):
        mutation = mutant.get("mutation", {})
        execution = mutant.get("execution", {})
        witness = mutant.get("distinguishing_witness", {})
        difference = witness.get("designated_difference", {})
        trace = witness.get("trace", {})
        steps = trace.get("steps", [])
        require(mutant.get("mutant_id") == f"mutant-{index:03d}", "mutant id/order differs")
        require(mutation.get("mutation_id") not in ids and mutation.get("mutated_source_sha256") not in hashes,
                "mutant identity/hash is duplicated")
        require(re.fullmatch(r"[0-9a-f]{64}", mutation.get("mutated_source_sha256", "")) is not None,
                "mutant source hash is malformed")
        require(execution.get("states_generated", 0) >= execution.get("distinct_states", 0) > 0
                and execution.get("search_depth", 0) > 0, "mutant graph was not exhausted")
        require(trace.get("initial_state_id") == steps[0].get("from_state_id")
                and all(a.get("to_state_id") == b.get("from_state_id") for a, b in zip(steps, steps[1:])),
                "mutant witness is disconnected")
        step_index = difference.get("step_index")
        require(isinstance(step_index, int) and 0 <= step_index < len(steps), "mutant witness index differs")
        edge = (difference.get("from_state_id"), difference.get("action"), difference.get("to_state_id"))
        step = steps[step_index]
        require(edge == (step.get("from_state_id"), step.get("action"), step.get("to_state_id")),
                "mutant designated edge differs from trace")
        direction = witness.get("direction")
        expected = {"mutant_accepts_oracle_invalid_edge": (False, True),
                    "mutant_rejects_oracle_valid_edge": (True, False)}.get(direction)
        require(expected is not None and (difference.get("present_in_exact"), difference.get("present_in_mutant")) == expected
                and difference.get("present_in_exact") == (edge in exact_edges),
                "mutant machine difference differs")
        if direction == "mutant_rejects_oracle_valid_edge":
            require(trace.get("initial_state_id") in exact_initials
                    and all((item["from_state_id"], item["action"], item["to_state_id"]) in exact_edges for item in steps),
                    "mutant rejected-edge trace is not exact")
        ids.add(mutation["mutation_id"]); hashes.add(mutation["mutated_source_sha256"])
        types[mutation["type"]] += 1; directions[direction] += 1
        records.append({"mutant_id": mutant["mutant_id"], "mutation_id": mutation["mutation_id"],
                        "type": mutation["type"], "direction": direction,
                        "action": difference["action"], "step_count": len(steps)})
    persisted = {sha256(item) for item in PACKAGE.rglob("*.tla")}
    require(not (hashes & persisted), "a mutated source was persisted")
    return {"suite": ref(path), "retained_mutant_count": 12,
            "mutation_type_counts": dict(sorted(types.items())),
            "witness_direction_counts": dict(sorted(directions.items())),
            "machine_distinguishing_witnesses": records,
            "all_references_hash_validated": True, "unchanged_exact_finite_config": True,
            "mutated_sources_persisted": False}


def validate_properties() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    path = PACKAGE / "candidate-property-audit.json"
    audit = load_json(path)
    require(audit.get("task_id") == TASK_ID and audit.get("artifact_kind") ==
            "exact_identity_candidate_upstream_config_property_audit", "property audit identity differs")
    for label in ("source", "manifest", "exact_source_identity"):
        checked_ref(audit["inputs"][label], f"property audit {label}")
    require(audit["inputs"]["candidate_sha256"] == audit["inputs"]["identity_candidate_sha256"],
            "property candidate is not exact identity")
    execution = audit["execution"]
    require(execution.get("docker_image_id") == IMAGE_ID and execution.get("network") == "none"
            and execution.get("jar_sha256") == TOOLS_SHA256
            and execution.get("toolchain") == {"pinned": True, "sha256": TOOLS_SHA256, "version": TOOLS_VERSION},
            "property audit toolchain differs")
    cases = audit.get("cases", [])
    require(len(cases) == 5 and {item["case_id"] for item in cases} == set(CONFIG_CASES),
            "property config case inventory differs")
    safety_records = []
    multi_records = []
    for case in cases:
        name = case["case_id"]
        filename, generated, distinct, depth = CONFIG_CASES[name]
        config_path = PACKAGE / "upstream/tlaplus/lockfree_skiplist" / filename
        require(case["config"] == {"bytes_unchanged": True, **ref(config_path)},
                f"property config binding differs: {name}")
        require(case.get("graph_and_coverage_match") is True and case["source"] == case["candidate"],
                f"source/candidate graph differs: {name}")
        run = case["candidate"]
        require(run.get("complete_exhaustive_search") is True and run.get("exit_code") == 0
                and (run.get("states_generated"), run.get("distinct_states"), run.get("depth")) ==
                (generated, distinct, depth), f"property raw graph counts differ: {name}")
        require(set(case["configured"]["invariants"]) == INVARIANTS
                and run.get("coverage") == {key: distinct for key in INVARIANTS},
                f"safety coverage differs: {name}")
        safety_records.append({"case_id": name, "invariants": sorted(INVARIANTS),
                               "distinct_states": distinct, "coverage_count_per_invariant": distinct})
        multi_records.append({"case_id": name, "config": ref(config_path),
                              "states_generated": generated, "distinct_states": distinct,
                              "depth": depth, "source_candidate_match": True})
    fairness = audit.get("fairness_cases", [])
    require(len(fairness) == 4, "fairness case count differs")
    expected_ids = {"active_ops_source_fair", "remove_bottom_source_fair",
                    "remove_mark_source_fair", "active_ops_source_unfair"}
    require({item["case_id"] for item in fairness} == expected_ids, "fairness case inventory differs")
    for item in fairness:
        expected = item.get("expected")
        require(item.get("source_verdict") == expected and item.get("candidate_verdict") == expected,
                f"fairness verdict differs: {item['case_id']}")
        if item["case_id"] == "active_ops_source_unfair":
            require(item.get("fairness") == "none_source_defined_Spec"
                    and item.get("specification") == "Spec"
                    and item["source_evidence"].get("counterexample_kind") == "lasso"
                    and item["candidate_evidence"].get("counterexample_kind") == "lasso"
                    and item["evaluator_config_selection"].get("only_change") ==
                    "SPECIFICATION_SpecFair_to_existing_source_Spec"
                    and item["evaluator_config_selection"].get("constants_changed") is False
                    and item["evaluator_config_selection"].get("finite_scope_changed") is False
                    and item["evaluator_config_selection"].get("property_changed") is False,
                    "unfair lasso discrimination differs")
    require(audit.get("claims") == {"calibration_acceptance": None, "official_pass": None},
            "property audit claims differ")
    return (
        {"audit": ref(path), "invariants": sorted(INVARIANTS), "cases": safety_records,
         "candidate_safety_gate": "pass"},
        {"audit": ref(path), "cases": fairness,
         "source_fairness_relation": audit["inputs"]["source_fairness_relation"],
         "candidate_liveness_fairness_gate": "pass"},
        {"audit": ref(path), "config_count": 5, "cases": multi_records,
         "all_source_candidate_graphs_and_coverage_match": True},
    )


def validate_robustness(multi_config: dict[str, Any]) -> dict[str, Any]:
    path = PACKAGE / "robustness-evidence.json"
    audit = load_json(path)
    require(audit.get("task_id") == TASK_ID and audit.get("diagnostic_only") is True
            and audit.get("official_pass", "missing") is None, "robustness identity/claims differ")
    for label, value in audit.get("provenance", {}).items():
        checked_ref(value, f"robustness {label}")
    for index, item in enumerate(audit.get("scope_inventory", [])):
        checked_ref(item, f"robustness scope inventory {index}")
    require(audit.get("method") == {"changes_source_config_constants_scope_or_predicates": False,
                                    "exact_candidate_is_header_only_identity_candidate": True,
                                    "fail_closed": True,
                                    "uses_only_pinned_upstream_source_and_configs": True},
            "robustness method differs")
    multiple = audit.get("multiple_upstream_configuration_check", {})
    require(multiple.get("state") == "pass" and multiple.get("config_count") == 5,
            "multi-config robustness did not pass")
    by_id = {item["case_id"]: item for item in multiple.get("results", [])}
    require(set(by_id) == set(CONFIG_CASES), "robustness config inventory differs")
    for expected in multi_config["cases"]:
        item = by_id[expected["case_id"]]
        require(item.get("config_sha256") == expected["config"]["sha256"]
                and item.get("states_generated") == expected["states_generated"]
                and item.get("distinct_states") == expected["distinct_states"]
                and item.get("depth") == expected["depth"]
                and item.get("source_candidate_graph_and_coverage_match") is True,
                f"robustness/property cross-check differs: {item['case_id']}")
    permutations = audit.get("permutation_checks", {})
    require(permutations.get("keys", {}).get("state") == "fail"
            and permutations["keys"]["proof"].get("initial_state_set_preserved") == "fail"
            and permutations["keys"]["proof"].get("labelled_edge_set_preserved") == "fail",
            "key permutation failure evidence differs")
    require(permutations.get("threads", {}).get("state") == "not_machine_checked",
            "thread permutation must remain unverified")
    require(permutations.get("cpus", {}).get("state") == "not_applicable",
            "CPU permutation applicability differs")
    claims = audit.get("claims", {})
    require(claims.get("exact_candidate_passes_all_pinned_upstream_configs") is True
            and claims.get("bounded_key_permutation_automorphism") is False
            and claims.get("bounded_thread_permutation_automorphism") is False
            and claims.get("full_robustness_gate") is False
            and claims.get("official_benchmark_pass", "missing") is None,
            "robustness claims differ")
    return {"audit": ref(path), "multi_config_state": "pass",
            "key_permutation_state": "fail", "thread_permutation_state": "not_machine_checked",
            "cpu_permutation_state": "not_applicable", "full_robustness_gate": False,
            "remaining_gaps": audit["remaining_gaps"]}


def build() -> dict[str, Any]:
    manifest, source_evidence = validate_manifest()
    contract, interface_evidence = validate_contract_interface()
    _, exact_evidence = validate_exact_binding(manifest, contract)
    action_evidence = validate_action_reachability()
    multiconfig_action_evidence = validate_multiconfig_action_reachability()
    trace_evidence = validate_trace_bases_and_replay()
    mutant_evidence = validate_mutants()
    safety_evidence, liveness_evidence, multi_evidence = validate_properties()
    robustness_evidence = validate_robustness(multi_evidence)
    checks = {
        "pinned_source_and_license": {"state": "pass", "evidence": source_evidence},
        "observable_state_and_init_next_binding": {"state": "pass", "evidence": interface_evidence},
        "exact_finite_binding_both_directions": {"state": "pass", "evidence": exact_evidence},
        "required_action_reachability": {
            "state": "fail",
            "reason": "one_required_action_unreachable_in_every_pinned_upstream_config",
            "evidence": {
                **action_evidence,
                "exact_deadlock_scope_coverage_state": "pass",
                "multi_config": multiconfig_action_evidence,
                "required_actions_missing_in_all_pinned_upstream_configs":
                    sorted(MULTICONFIG_UNREACHABLE_ACTIONS),
                "replacement_or_upstream_fix_required": True,
            },
        },
        "positive_and_negative_trace_discrimination": {"state": "pass", "evidence": trace_evidence},
        "protocol_mutant_discrimination": {"state": "pass", "evidence": mutant_evidence},
        "hidden_safety_properties": {"state": "pass", "evidence": safety_evidence},
        "liveness_and_fairness": {"state": "pass", "evidence": liveness_evidence},
        "multiple_upstream_configurations": {"state": "pass", "evidence": multi_evidence},
        "constant_and_permutation_robustness": {"state": "partial", "evidence": robustness_evidence},
        "independent_reviews": {"state": "missing", "evidence": {"expert_a_complete": False,
                                                                      "expert_b_complete": False,
                                                                      "adjudication_complete": False}},
    }
    return {
        "schema_version": "1.0", "artifact_kind": "calibration_evidence_dossier",
        "generation": {"mode": "mechanical_task_local_evidence_join_v1", "generator": GENERATOR,
                       "creates_protocol_semantics": False, "creates_properties_or_scopes": False,
                       "diagnostic_only": True},
        "task_id": TASK_ID, "checks": checks,
        "summary": {"required_checks_complete": False,
                    "missing_or_partial_checks": ["required_action_reachability",
                                                  "constant_and_permutation_robustness",
                                                  "independent_reviews"],
                    "independent_reviews_complete": False,
                    "eligible_for_accepted_calibration_decision": False,
                    "calibration_accepted": False, "official_pass": None},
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
            raise SystemExit(f"stale calibration evidence: {OUTPUT.relative_to(ROOT)}")
        return 0
    OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
