#!/usr/bin/env python3
"""Promote safe frozen full-state trace graphs without running TLC."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path(__file__).resolve()
TRACE_ROOT = ROOT / "trace-bases"
REPORT = ROOT / "registry/task-local-trace-promotion-batch-v1.json"
EXPECTED_SAFE_BATCH = {
    "asyncio-lock-cancel-holder-bug",
    "btree-key-value-store-core",
    "kame-chunk-recycle-microscopic",
    "kame-orphan-chain-adoption",
    "kayadb-wal-crash-recovery",
    "reusable-thread-barrier-core",
}
ALREADY_PROMOTED = {
    "kame-separate-counts-orphan-chain",
    "synchronous-termination-abstraction",
}


class Ineligible(ValueError):
    def __init__(self, reason: str, detail: str):
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def evidence(path: Path) -> dict[str, str]:
    return {"path": relative(path), "sha256": sha256(path)}


def evidence_bytes(path: Path, content: bytes) -> dict[str, str]:
    return {"path": relative(path), "sha256": sha256_bytes(content)}


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {relative(path)}")
    return value


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML mapping: {relative(path)}")
    return value


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.removesuffix(".py"), path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load helper: {name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def require_committed(path: Path) -> None:
    expected = subprocess.run(
        ["git", "show", f"HEAD:{relative(path)}"], cwd=ROOT, check=True, capture_output=True,
    ).stdout
    if path.read_bytes() != expected:
        raise Ineligible("frozen_basis_not_committed", f"worktree drift: {relative(path)}")


def validate_reference(reference: dict[str, Any], label: str) -> None:
    raw, expected = reference.get("path"), reference.get("sha256")
    if not isinstance(raw, str) or not isinstance(expected, str):
        raise Ineligible("stale_provenance", f"{label} lacks a path/hash")
    path = ROOT / raw
    if not path.is_file() or path.is_symlink() or sha256(path) != expected:
        raise Ineligible("stale_provenance", f"{label} hash differs: {raw}")


def validate_all_references(value: Any, label: str) -> None:
    if isinstance(value, dict):
        if "path" in value and "sha256" in value:
            validate_reference(value, label)
        for key, child in value.items():
            validate_all_references(child, f"{label}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            validate_all_references(child, f"{label}[{index}]")


def validate_interface_evidence(items: Any) -> None:
    if not isinstance(items, list):
        raise Ineligible("stale_provenance", "interface evidence list is absent")
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise Ineligible("stale_provenance", f"interface evidence {index} is invalid")
        if item.get("role") != "observable_interface_section":
            validate_reference(item, f"interface.evidence[{index}]")
            continue
        raw, expected = item.get("path"), item.get("sha256")
        path = ROOT / str(raw)
        if not path.is_file() or not isinstance(expected, str):
            raise Ineligible("stale_provenance", "observable interface section source is absent")
        prompt = path.read_text(encoding="utf-8")
        headings = list(re.finditer(r"(?m)^##[ \t]+(.+?)[ \t]*$", prompt))
        matches = [entry for entry in headings if entry.group(1) == "Observable Interface"]
        if len(matches) != 1:
            raise Ineligible("stale_provenance", "Observable Interface section is not unique")
        later = [entry for entry in headings if entry.start() > matches[0].end()]
        end = later[0].start() if later else len(prompt)
        digest = sha256_bytes(prompt[matches[0].end():end].encode())
        if digest != expected:
            raise Ineligible("stale_provenance", "Observable Interface section hash differs")


def action_name(signature: str) -> str:
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(?:\([^)]*\))?", signature)
    if match is None:
        raise Ineligible("invalid_action_interface", f"invalid action signature: {signature}")
    return match.group(1)


def inspect_basis(path: Path) -> dict[str, Any]:
    require_committed(path)
    payload = load_json(path)
    task_id = payload.get("task_id")
    if not isinstance(task_id, str) or path.name != f"{task_id}-small-v1.json":
        raise Ineligible("invalid_frozen_basis", "task id and frozen filename differ")
    if task_id in ALREADY_PROMOTED:
        raise Ineligible("already_promoted", "task already has audited task-local trace evidence")
    if (
        payload.get("artifact_kind") != "bounded_projected_trace_basis"
        or payload.get("diagnostic_only") is not True
        or payload.get("official_pass", "missing") is not None
        or payload.get("claims", {}).get("official_benchmark_pass", "missing") is not None
        or payload.get("claims", {}).get("machine_extracted_from_exhausted_oracle_graph") is not True
        or payload.get("exhaustion", {}).get("states_left_on_queue") != 0
    ):
        raise Ineligible("invalid_frozen_basis", "frozen trace evidence is not exact diagnostic evidence")
    try:
        validate_all_references(payload.get("provenance", {}), "frozen.provenance")
    except Ineligible:
        raise
    package = ROOT / "breadth-tasks" / task_id
    contract_path = package / "semantic-contract.yaml"
    interface_path = package / "observable-interface.yaml"
    dossier_path = package / "finite-evaluation-dossier.yaml"
    if not all(path.is_file() for path in (contract_path, dossier_path)):
        raise Ineligible("missing_semantic_binding", "contract or finite dossier is absent")
    contract, dossier = load_yaml(contract_path), load_yaml(dossier_path)
    graph = payload.get("projected_graph", {})
    states, edges = graph.get("states"), graph.get("edges")
    variables = payload.get("projection", {}).get("variables")
    if (
        not isinstance(states, list) or not isinstance(edges, list)
        or len(states) != payload.get("exhaustion", {}).get("distinct_raw_states")
        or variables != contract.get("variables")
    ):
        raise Ineligible("not_exact_full_state_projection", "projection does not preserve every concrete state")
    directions = dossier.get("execution", {}).get("directions", {})
    if (
        dossier.get("claims", {}).get("bounded_bidirectional_equivalence") is not True
        or dossier.get("claims", {}).get("official_benchmark_pass", "missing") is not None
        or set(directions) != {"candidate_behavior_in_oracle", "oracle_behavior_in_candidate"}
        or any(item.get("verdict") != "pass" or item.get("exhaustive") is not True
               for item in directions.values())
    ):
        raise Ineligible("missing_exact_identity", "finite dossier lacks exhaustive bidirectional identity")
    actions = graph.get("actions")
    if not interface_path.is_file():
        raise Ineligible("missing_required_action_labels", "observable action interface is absent")
    interface = load_yaml(interface_path)
    validate_interface_evidence(interface.get("evidence_files"))
    signatures = interface.get("interface", {}).get("actions")
    if not isinstance(signatures, list) or not signatures:
        raise Ineligible("missing_required_action_labels", "prompt-required action inventory is absent")
    required_actions = [action_name(signature) for signature in signatures]
    if actions == ["Next"]:
        raise Ineligible("generic_next_labels", "graph labels only the aggregate Next operator")
    if set(actions or []) != set(required_actions):
        missing = sorted(set(required_actions) - set(actions or []))
        extra = sorted(set(actions or []) - set(required_actions))
        raise Ineligible("required_action_mismatch", f"missing={missing}; extra={extra}")
    symbol_evidence = [
        item for item in interface.get("symbol_evidence", []) if item.get("kind") == "action"
    ]
    if {item.get("name") for item in symbol_evidence} != set(required_actions):
        raise Ineligible("invalid_action_interface", "source action evidence does not match required actions")
    for item in symbol_evidence:
        validate_reference(item, f"action.{item.get('name')}")
        source = ROOT / item["path"]
        line = item.get("line")
        lines = source.read_text(encoding="utf-8").splitlines()
        if not isinstance(line, int) or line < 1 or line > len(lines) or re.match(
            rf"^\s*{re.escape(item['name'])}(?:\(|\s*==)", lines[line - 1]
        ) is None:
            raise Ineligible("invalid_action_interface", f"source line differs for {item['name']}")
    edge_counts = Counter(item.get("action") for item in edges)
    if any(edge_counts[name] <= 0 for name in required_actions):
        raise Ineligible("unreachable_required_action", "a prompt-required action has no exact edge")
    return {
        "task_id": task_id, "path": path, "payload": payload, "package": package,
        "contract_path": contract_path, "interface_path": interface_path,
        "dossier_path": dossier_path, "interface": interface,
        "required_actions": sorted(required_actions), "edge_counts": edge_counts,
        "symbol_evidence": symbol_evidence,
    }


def render_json(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def promote(item: dict[str, Any], selector: Any, negative_generator: Any) -> dict[Path, bytes]:
    task_id, package = item["task_id"], item["package"]
    frozen_path = item["path"]
    positive_path = package / "projected-trace-basis.json"
    negative_path = package / "negative-trace-basis.json"
    action_path = package / "action-reachability.json"
    positive = selector.select(copy.deepcopy(item["payload"]))
    positive["provenance"]["frozen_trace_basis"] = evidence(frozen_path)
    positive["provenance"]["task_local_promotion"] = {
        **evidence(SCRIPT), "mode": "copy_exact_graph_and_reselect_existing_edges",
        "no_new_execution": True, "changes_protocol_semantics": False,
        "changes_finite_scope": False,
    }
    positive["diagnostic_only"] = True
    positive["official_pass"] = None
    positive["claims"]["official_benchmark_pass"] = None
    positive_bytes = render_json(positive)
    with tempfile.TemporaryDirectory(prefix=".trace-promotion-", dir=ROOT) as raw:
        temporary = Path(raw) / "positive.json"
        temporary.write_bytes(positive_bytes)
        negative = negative_generator.derive(temporary)
    negative["provenance"]["positive_trace_basis"] = evidence_bytes(positive_path, positive_bytes)
    negative["provenance"]["frozen_trace_basis"] = evidence(frozen_path)
    negative["provenance"]["task_local_promotion"] = evidence(SCRIPT)
    negative["diagnostic_only"] = True
    negative["official_pass"] = None
    negative["claims"]["official_benchmark_pass"] = None
    negative_bytes = render_json(negative)
    positive_trace_ids = {
        name: [trace["trace_id"] for trace in positive["positive_traces"]
               if any(step["action"] == name for step in trace["steps"])]
        for name in item["required_actions"]
    }
    records = []
    by_name = {record["name"]: record for record in item["symbol_evidence"]}
    for name in item["required_actions"]:
        source = by_name[name]
        records.append({
            "name": name, "signature": source["signature"], "arity": source["arity"],
            "module": source["module"], "path": source["path"], "sha256": source["sha256"],
            "line": source["line"], "immutable_url": source.get("immutable_url"),
            "projected_edge_count": item["edge_counts"][name],
            "reachable_in_exact_graph": True,
            "positive_trace_ids": positive_trace_ids[name],
        })
    action = {
        "schema_version": "1.0", "artifact_kind": "exact_source_action_reachability",
        "task_id": task_id, "diagnostic_only": True, "official_pass": None,
        "generation": {"mode": "mechanical_frozen_graph_promotion_v1",
                       "no_new_execution": True, "changes_protocol_semantics": False,
                       "changes_finite_scope": False},
        "coverage": {
            "source_disjunct_count": len(records), "reachable_disjunct_count": len(records),
            "unreachable_disjunct_count": 0, "reachable_actions": item["required_actions"],
            "unreachable_actions": [], "every_required_action_reachable": True,
            "every_reachable_action_has_positive_trace": all(positive_trace_ids.values()),
        },
        "source_actions": records,
        "provenance": {
            "generator": evidence(SCRIPT), "frozen_trace_basis": evidence(frozen_path),
            "projected_trace_basis": evidence_bytes(positive_path, positive_bytes),
            "negative_trace_basis": evidence_bytes(negative_path, negative_bytes),
            "observable_interface": evidence(item["interface_path"]),
            "semantic_contract": evidence(item["contract_path"]),
            "finite_evaluation_dossier": evidence(item["dossier_path"]),
        },
        "claims": {"official_pass": None, "calibration_acceptance": None},
    }
    if not action["coverage"]["every_reachable_action_has_positive_trace"]:
        raise ValueError(f"{task_id}: selected traces do not witness every required action")
    return {positive_path: positive_bytes, negative_path: negative_bytes,
            action_path: render_json(action)}


def build() -> tuple[dict[Path, bytes], bytes]:
    selector = load_script("select_action_covering_projected_traces.py")
    negative = load_script("derive_negative_projected_traces.py")
    outputs: dict[Path, bytes] = {}
    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    paths = sorted(TRACE_ROOT.glob("*-small-v1.json"))
    for path in paths:
        task_id = path.name.removesuffix("-small-v1.json")
        try:
            item = inspect_basis(path)
            task_outputs = promote(item, selector, negative)
            outputs.update(task_outputs)
            eligible.append({
                "task_id": task_id, "frozen_trace_basis": evidence(path),
                "state_count": len(item["payload"]["projected_graph"]["states"]),
                "edge_count": len(item["payload"]["projected_graph"]["edges"]),
                "required_actions": item["required_actions"],
                "outputs": [evidence_bytes(target, content)
                            for target, content in sorted(task_outputs.items())],
            })
        except Ineligible as error:
            excluded.append({"task_id": task_id, "reason": error.reason, "detail": error.detail})
    selected = {item["task_id"] for item in eligible}
    if selected != EXPECTED_SAFE_BATCH or len(paths) != 25 or len(excluded) != 19:
        raise ValueError(
            f"safe frozen-trace batch drift: selected={sorted(selected)}, total={len(paths)}, excluded={len(excluded)}"
        )
    reason_counts = Counter(item["reason"] for item in excluded)
    report = {
        "schema_version": "1.0", "artifact_kind": "task_local_trace_promotion_batch",
        "batch_id": "task-local-trace-promotion-batch-v1", "diagnostic_only": True,
        "official_pass": None,
        "generation": {"generator": evidence(SCRIPT), "no_new_execution": True,
                       "changes_protocol_semantics": False, "changes_finite_scope": False,
                       "selector": evidence(ROOT / "scripts/select_action_covering_projected_traces.py"),
                       "negative_deriver": evidence(ROOT / "scripts/derive_negative_projected_traces.py")},
        "summary": {"frozen_basis_count": len(paths), "eligible_count": len(eligible),
                    "excluded_count": len(excluded), "task_output_count": len(outputs),
                    "exclusion_reason_counts": dict(sorted(reason_counts.items()))},
        "eligibility": {
            "requires_committed_frozen_basis": True,
            "requires_current_hash_provenance": True,
            "requires_exhausted_exact_full_state_projection": True,
            "requires_exhaustive_bidirectional_source_identity": True,
            "requires_exact_prompt_action_labels": True,
            "requires_reachable_edge_for_every_required_action": True,
        },
        "eligible_tasks": eligible, "excluded_tasks": excluded,
        "claims": {"official_pass": None, "calibration_acceptance": None},
    }
    return outputs, render_json(report)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, report = build()
    outputs[REPORT] = report
    if args.check:
        stale = [relative(path) for path, content in outputs.items()
                 if not path.is_file() or path.read_bytes() != content]
        if stale:
            raise SystemExit("stale task-local trace promotion outputs: " + ", ".join(stale))
        return 0
    for path, content in outputs.items():
        path.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
