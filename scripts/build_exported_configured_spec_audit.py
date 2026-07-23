#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

import build_contract_scaffolding_audit as scaffolding
import run_declared_surface_gold_probe as probe_runner


ROOT = Path(__file__).resolve().parents[1]
NEXT_AUDIT = ROOT / "registry/next-semantic-binding-audit.yaml"
CONTRACT_AUDIT = ROOT / "registry/contract-scaffolding-audit.yaml"
DEFAULT_OUTPUT = (
    ROOT / "registry/exported-configured-spec-resolution-audit-v1.json"
)
AUDIT_VERSION = "exported-configured-spec-resolution-v1"
TASK_IDS = (
    "phantom-read-copy-update-memory-safety",
    "snapshot-isolation-key-value-store",
    "lamport-fast-mutual-exclusion",
    "disk-paxos-hdisk-synod",
    "boulangerie-model-checker",
    "pingcap-resolved-ts",
    "dfinity-governance-ledger",
    "dfinity-sns-governance-ledger",
    "ccf-abstract-consensus",
    "bosco-byzantine-consensus",
    "dijkstra-mutex-four-processors",
    "ringmaster-checkpoint-coordination",
    "crash-fault-folklore-broadcast",
    "lamport-clocked-mutual-exclusion",
    "single-lane-bridge-coordination",
    "nonblocking-atomic-commit",
    "nonblocking-atomic-commit-state-model",
    "dijkstra-scholten-termination-checker",
    "ewd687a-diffusing-termination",
    "echo-wave-checker",
    "sailfish-dag-consensus-checker",
    "ewd840-json-trace-export",
    "disruptor-spmc-apalache",
    "one-communication-step-consensus",
    "disruptor-mpmc-apalache",
    "practical-smr-multipaxos",
    "write-through-cache-refinement",
)


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def task_probe(record: dict[str, Any]) -> dict[str, Any]:
    manifest_path = ROOT / record["manifest_path"]
    manifest = load_yaml(manifest_path)
    configs = [
        item
        for item in manifest["local_files"]
        if item.get("role") == "config"
    ]
    if not configs:
        raise ValueError(f"{record['task_id']}: no imported config")
    source_local_path = ROOT / record["root"]["local_path"]
    package_path = manifest_path.parent
    source_relative_path = source_local_path.relative_to(package_path)
    same_stem_configs = [
        item
        for item in configs
        if Path(item["local_path"]).with_suffix(".tla") == source_relative_path
    ]
    config = same_stem_configs[0] if len(same_stem_configs) == 1 else configs[0]
    source = ROOT / record["root"]["local_path"]
    return {
        "task_id": record["task_id"],
        "domain": record["domain"],
        "manifest_path": record["manifest_path"],
        "package_path": manifest_path.parent.relative_to(ROOT).as_posix(),
        "source_path": record["root"]["local_path"],
        "source_bytes": source.stat().st_size,
        "source_sha256": record["root"]["sha256"],
        "module_name": record["root"]["module_name"],
        "constants": record["declared_surface"]["constants"],
        "variables": record["declared_surface"]["variables"],
        "config_local_path": config["local_path"],
        "config_upstream_path": config["upstream_path"],
        "config_sha256": config["sha256"],
    }


def build_report() -> dict[str, Any]:
    contract_audit = load_yaml(CONTRACT_AUDIT)
    records = {
        item["task_id"]: item for item in contract_audit["tasks"]
    }
    head_paths = scaffolding._git_head_paths()
    tasks = []
    counts: dict[str, int] = {}
    for task_id in TASK_IDS:
        record = records.get(task_id)
        if record is None:
            manifest_path = f"tasks/{task_id}/task.yaml"
            record = scaffolding._record(
                {"task_id": task_id, "manifest_path": manifest_path},
                head_paths,
            )
        selected = task_probe(record)
        try:
            aliases, evidence = (
                probe_runner.infer_audited_configured_spec_aliases(selected)
            )
            exported = (
                evidence["specification_definition"].get("mode")
                == probe_runner.EXPORTED_CONFIGURED_SPEC_MODE
            )
            outcome = (
                "resolved_transitive_unqualified_export"
                if exported
                else "resolved_existing_root_definition"
            )
            selected = {
                **selected,
                "adapter_outcome": outcome,
                "resolved_aliases": aliases,
                "configured_spec_alias_evidence": evidence,
            }
        except ValueError as error:
            outcome = "rejected"
            selected = {
                **selected,
                "adapter_outcome": outcome,
                "rejection": {
                    "type": type(error).__name__,
                    "message": str(error),
                },
            }
        counts[outcome] = counts.get(outcome, 0) + 1
        tasks.append(selected)
    tasks.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    return {
        "schema_version": "1.0",
        "audit_version": AUDIT_VERSION,
        "generated_at": "2026-07-21",
        "adapter_mode": probe_runner.EXPORTED_CONFIGURED_SPEC_MODE,
        "inputs": {
            "next_audit": {
                "path": NEXT_AUDIT.relative_to(ROOT).as_posix(),
                "frozen_group": "operator_resolution_adapter_gap",
            },
            "contract_audit": {
                "path": CONTRACT_AUDIT.relative_to(ROOT).as_posix(),
                "use": "task root and declared-surface lookup",
            },
            "adapter": {
                "path": (
                    ROOT / "scripts/run_declared_surface_gold_probe.py"
                ).relative_to(ROOT).as_posix(),
                "sha256": sha256(
                    (
                        ROOT / "scripts/run_declared_surface_gold_probe.py"
                    ).read_bytes()
                ),
            },
        },
        "policy": {
            "manifest_hashed_module_closure_only": True,
            "public_exports": ["EXTENDS", "bare unnamed INSTANCE"],
            "named_instances": "rejected",
            "instance_substitutions": "rejected",
            "ambiguous_definitions": "rejected",
            "canonical_spec_decomposition_required": True,
            "invented_constants_or_transitions": False,
        },
        "summary": {
            "tasks_audited": len(tasks),
            "by_outcome": dict(sorted(counts.items())),
        },
        "tasks": tasks,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = build_report()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.check:
        if not args.output.is_file() or args.output.read_text() != rendered:
            raise SystemExit("exported configured-spec audit is stale")
        return 0
    args.output.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
