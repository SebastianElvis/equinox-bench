#!/usr/bin/env python3
"""Build the focused v2 audit for two exact upstream scope reductions."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "registry/upstream-smaller-config-audit-v2.json"
CASES = {
    "pingcap-distributed-transaction": {
        "report": "registry/declared-surface-config-binding-retry-v1.json",
        "from_config": "DistributedTransaction/Test1.cfg",
        "to_config": "DistributedTransaction/Test3.cfg",
        "from_scope_module": "DistributedTransaction/Test1.tla",
        "to_scope_module": "DistributedTransaction/Test3.tla",
        "entrypoint": {"kind": "INIT_NEXT", "init": "Init", "next": "Next"},
        "reduction": {
            "dimension": "clients",
            "from_cardinality": 3,
            "to_cardinality": 2,
            "preserved": {"keys": 2},
        },
    },
    "disruptor-mpmc": {
        "report": "registry/declared-surface-configured-spec-second5-v1.json",
        "from_config": "specifications/Disruptor/Disruptor_MPMC.cfg",
        "to_config": "specifications/Disruptor/Disruptor_MPMC_liveliness.cfg",
        "from_scope_module": None,
        "to_scope_module": None,
        "entrypoint": {"kind": "SPECIFICATION", "operator": "Spec"},
        "reduction": {
            "dimension": "Readers",
            "from_cardinality": 3,
            "to_cardinality": 2,
            "preserved": {
                "Writers": 2,
                "MaxPublished": 10,
                "Size": 4,
            },
        },
    },
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected mapping: {path}")
    return value


def task_from_report(path: Path, task_id: str) -> dict[str, Any]:
    report = json.loads(path.read_text(encoding="utf-8"))
    matches = [task for task in report["tasks"] if task["task_id"] == task_id]
    if len(matches) != 1 or matches[0]["classification"] != "timeout":
        raise ValueError(f"expected one frozen timeout for {task_id}")
    return matches[0]


def config_record(manifest: dict[str, Any], upstream_path: str) -> dict[str, str]:
    matches = [
        item
        for item in manifest["local_files"]
        if item.get("role") == "config" and item["upstream_path"] == upstream_path
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one imported config: {upstream_path}")
    return matches[0]


def immutable_url(manifest: dict[str, Any], upstream_path: str) -> str:
    source = manifest["source"]
    return f"{source['repository']}/blob/{source['commit']}/{upstream_path}"


def configured_entrypoint(text: str) -> dict[str, str]:
    specification = re.search(r"(?m)^\s*SPECIFICATION\s*\n?\s*([A-Za-z][A-Za-z0-9_]*)", text)
    if specification:
        return {"kind": "SPECIFICATION", "operator": specification.group(1)}
    init = re.search(r"(?m)^\s*INIT\s*\n?\s*([A-Za-z][A-Za-z0-9_]*)", text)
    next_operator = re.search(r"(?m)^\s*NEXT\s*\n?\s*([A-Za-z][A-Za-z0-9_]*)", text)
    if init and next_operator:
        return {"kind": "INIT_NEXT", "init": init.group(1), "next": next_operator.group(1)}
    raise ValueError("configuration has no audited transition entrypoint")


def build_audit() -> dict[str, Any]:
    tasks = []
    proofs = []
    for task_id, case in CASES.items():
        report_path = ROOT / case["report"]
        source_task = task_from_report(report_path, task_id)
        manifest_path = ROOT / source_task["manifest_path"]
        manifest = load_yaml(manifest_path)
        package = manifest_path.parent
        before = config_record(manifest, case["from_config"])
        after = config_record(manifest, case["to_config"])
        before_path = package / before["local_path"]
        after_path = package / after["local_path"]
        if sha256(before_path) != before["sha256"] or sha256(after_path) != after["sha256"]:
            raise ValueError(f"config byte drift for {task_id}")
        before_entrypoint = configured_entrypoint(before_path.read_text(encoding="utf-8"))
        after_entrypoint = configured_entrypoint(after_path.read_text(encoding="utf-8"))
        if before_entrypoint != case["entrypoint"] or after_entrypoint != case["entrypoint"]:
            raise ValueError(f"transition entrypoint differs for {task_id}")

        scope_modules = []
        for role, upstream_path in (
            ("timed_out", case["from_scope_module"]),
            ("smaller", case["to_scope_module"]),
        ):
            if upstream_path is None:
                continue
            matches = [
                item
                for item in manifest["local_files"]
                if item["upstream_path"] == upstream_path
            ]
            if len(matches) != 1:
                raise ValueError(f"missing scope module: {upstream_path}")
            item = matches[0]
            path = package / item["local_path"]
            if sha256(path) != item["sha256"]:
                raise ValueError(f"scope module byte drift: {upstream_path}")
            scope_modules.append(
                {
                    "role": role,
                    "upstream_path": upstream_path,
                    "local_path": item["local_path"],
                    "sha256": item["sha256"],
                    "immutable_url": immutable_url(manifest, upstream_path),
                }
            )

        frozen = {
            key: source_task[key]
            for key in (
                "task_id",
                "domain",
                "manifest_path",
                "package_path",
                "source_path",
                "source_bytes",
                "source_sha256",
                "module_name",
                "constants",
                "variables",
            )
        }
        frozen.update(
            {
                "config_local_path": after["local_path"],
                "config_upstream_path": after["upstream_path"],
                "config_sha256": after["sha256"],
            }
        )
        for key in ("init_next_operator_evidence", "operator_export_candidate_rank"):
            if source_task.get(key) is not None:
                frozen[key] = source_task[key]
        tasks.append(frozen)
        proofs.append(
            {
                "task_id": task_id,
                "root_transition_module": {
                    "upstream_path": manifest["source"]["root"],
                    "local_path": source_task["source_path"],
                    "sha256": source_task["source_sha256"],
                    "immutable_url": immutable_url(manifest, manifest["source"]["root"]),
                },
                "configured_entrypoint_before": before_entrypoint,
                "configured_entrypoint_after": after_entrypoint,
                "same_transition_entrypoint": True,
                "timed_out_config": {
                    **before,
                    "immutable_url": immutable_url(manifest, before["upstream_path"]),
                },
                "smaller_config": {
                    **after,
                    "immutable_url": immutable_url(manifest, after["upstream_path"]),
                },
                "scope_modules": scope_modules,
                "strict_finite_scope_reduction": case["reduction"],
                "source_timeout_report": {
                    "path": case["report"],
                    "sha256": sha256(report_path),
                },
            }
        )
    tasks.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    proofs.sort(key=lambda item: item["task_id"])
    return {
        "schema_version": "2.0",
        "generated_at": "2026-07-21",
        "policy": {
            "same_transition_relation": "same immutable root and configured Init/Next or Spec entrypoint",
            "scope": "strict reduction copied from a pinned upstream config/wrapper",
            "no_invented_assignments": True,
            "checked_properties_do_not_define_transition_relation": True,
        },
        "summary": {"audited": 2, "exact_smaller": 2},
        "tasks": tasks,
        "proofs": proofs,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    rendered = json.dumps(build_audit(), indent=2, sort_keys=True) + "\n"
    if args.check:
        if output.read_text(encoding="utf-8") != rendered:
            raise SystemExit("upstream smaller-config v2 audit is stale")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
