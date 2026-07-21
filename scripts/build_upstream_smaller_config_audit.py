#!/usr/bin/env python3
"""Rank frozen semantic timeouts by exact upstream smaller-config evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "registry/upstream-smaller-config-audit-v1.json"
SELF_RELATIVE_PATH = DEFAULT_OUTPUT.relative_to(ROOT).as_posix()

# These are not invented assignments. Each target is a second configuration
# committed beside the timed-out configuration in the same pinned artifact.
EXACT_SMALLER_CONFIGS = {
    "snapshot-isolation-key-value-store": {
        "upstream_path": "specifications/KeyValueStore/MCKVSSafetySmall.cfg",
        "strict_reduction": {
            "constant": "Key",
            "timed_out_cardinality": 3,
            "smaller_cardinality": 2,
        },
    },
    "practical-smr-multipaxos": {
        "upstream_path": "specifications/MultiPaxos-SMR/MultiPaxos_MC_small.cfg",
        "strict_reduction": {
            "constant": "Writes",
            "timed_out_cardinality": 2,
            "smaller_cardinality": 1,
        },
    },
}

DIRECT_PRIORITY = [
    "poison-apple-blocking-queue",
    "pingcap-raft-merge",
    "raft-and-fsync",
    "pull-raft-variant-2",
    "standard-raft",
    "kraft-pull-raft",
    "kafka-consumer-group-kip-848",
    "raft-reconfiguration-joint-consensus",
    "kafka-replication-kraft-v3-5",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected mapping: {path}")
    return payload


def committed_probe_reports() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "registry/declared-surface-*.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return [ROOT / line for line in result.stdout.splitlines() if line]


def immutable_url(manifest: dict[str, Any], upstream_path: str) -> str:
    source = manifest["source"]
    return (
        f"{source['repository']}/blob/{source['commit']}/{upstream_path}"
    )


def imported_configs(manifest: dict[str, Any], package: Path) -> list[dict[str, str]]:
    by_upstream = {
        item["upstream_path"]: item
        for item in manifest["local_files"]
        if item.get("role") == "config"
    }
    configs = []
    for upstream_path in manifest["source"]["configs"]:
        item = by_upstream[upstream_path]
        local_path = item["local_path"]
        path = package / local_path
        if sha256(path) != item["sha256"]:
            raise ValueError(f"config hash drift: {path}")
        configs.append(
            {
                "upstream_path": upstream_path,
                "local_path": local_path,
                "sha256": item["sha256"],
                "immutable_url": immutable_url(manifest, upstream_path),
            }
        )
    return configs


def build_audit() -> dict[str, Any]:
    timeout_occurrences: dict[str, list[tuple[Path, dict[str, Any]]]] = {}
    report_dates: list[str] = []
    for report_path in committed_probe_reports():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        # Retry outputs pin this audit by hash. Feeding those outputs back into
        # their own frozen input would create a content-hash cycle.
        if (
            report.get("selection", {}).get("frozen_input") == SELF_RELATIVE_PATH
            or report.get("execution", {}).get("audited_timeout_retry") is True
        ):
            continue
        if isinstance(report.get("generated_at"), str):
            report_dates.append(report["generated_at"])
        for task in report.get("tasks", []):
            if task.get("classification") == "timeout":
                timeout_occurrences.setdefault(task["task_id"], []).append(
                    (report_path, task)
                )

    ranking = []
    retry_inputs = []
    for task_id, occurrences in timeout_occurrences.items():
        # Prefer a frozen task carrying audited inherited Init/Next evidence.
        report_path, task = max(
            occurrences,
            key=lambda item: (
                item[1].get("init_next_operator_evidence") is not None,
                item[0].as_posix(),
            ),
        )
        manifest_path = ROOT / task["manifest_path"]
        manifest = load_yaml(manifest_path)
        package = manifest_path.parent
        configs = imported_configs(manifest, package)
        current = next(
            config
            for config in configs
            if config["upstream_path"] == task["config_upstream_path"]
        )
        exact = EXACT_SMALLER_CONFIGS.get(task_id)
        if exact is not None:
            alternative = next(
                config
                for config in configs
                if config["upstream_path"] == exact["upstream_path"]
            )
            status = "exact_strictly_smaller_upstream_config"
            frozen = {
                key: task[key]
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
                    "config_local_path": alternative["local_path"],
                    "config_upstream_path": alternative["upstream_path"],
                    "config_sha256": alternative["sha256"],
                }
            )
            for key in (
                "init_next_operator_evidence",
                "operator_export_candidate_rank",
            ):
                if key in task:
                    frozen[key] = task[key]
            retry_inputs.append(frozen)
        else:
            alternative = None
            status = (
                "alternate_upstream_config_not_strictly_smaller"
                if len(configs) > 1
                else "no_alternate_upstream_config"
            )

        report_names = sorted(
            path.relative_to(ROOT).as_posix() for path, _ in occurrences
        )
        rank_group = (
            0
            if exact is not None
            else 1
            if task_id in DIRECT_PRIORITY
            else 2
            if any("configured-spec" in name for name in report_names)
            else 3
        )
        ranking.append(
            {
                "task_id": task_id,
                "rank_group": rank_group,
                "status": status,
                "timed_out_config": current,
                "exact_smaller_config": alternative,
                "strict_reduction": (
                    exact["strict_reduction"] if exact is not None else None
                ),
                "all_imported_configs": configs,
                "timeout_reports": report_names,
                "selected_frozen_source_report": report_path.relative_to(
                    ROOT
                ).as_posix(),
            }
        )

    ranking.sort(key=lambda item: (item["rank_group"], item["task_id"]))
    retry_inputs.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    by_status: dict[str, int] = {}
    for item in ranking:
        by_status[item["status"]] = by_status.get(item["status"], 0) + 1
    return {
        "schema_version": "1.0",
        "generated_at": max(report_dates),
        "policy": {
            "reports": "committed declared-surface reports only",
            "assignments": "pinned upstream configurations only",
            "no_invented_finite_values": True,
            "strictly_smaller_requires": (
                "an imported upstream config with an explicitly smaller "
                "finite constant cardinality"
            ),
        },
        "summary": {
            "unique_timeout_tasks": len(ranking),
            "retryable_exact_smaller_configs": len(retry_inputs),
            "by_status": dict(sorted(by_status.items())),
        },
        # This subset is directly consumable as --frozen-input by the probe.
        "tasks": retry_inputs,
        "ranking": ranking,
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
            raise SystemExit("upstream smaller-config audit is stale")
        return 0
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
