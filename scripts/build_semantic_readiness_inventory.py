#!/usr/bin/env python3
"""Build an evidence-only semantic-readiness inventory for the scored slate."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth import (  # noqa: E402
    BreadthFileRole,
    BreadthTask,
)


SLATE = ROOT / "registry" / "scored-slate.yaml"
OUTPUT = ROOT / "registry" / "semantic-readiness.yaml"
GENERATED_AT = "2026-07-21"
EXPECTED_TASKS = 150
PROVISIONAL_LICENSE = "license_pending_private_calibration_only"
OPTIONAL_EVIDENCE = {
    "observable_interface": "observable-interface.yaml",
    "finite_evaluation_dossier": "finite-evaluation-dossier.yaml",
    "semantic_contract": "semantic-contract.yaml",
}
CLASS_ORDER = (
    "contract_mapping_available",
    "finite_dossier_available",
    "bounded_config_available",
    "oracle_only",
    "evidence_incomplete",
)
BLOCKER_ORDER = (
    "missing_imported_config",
    "missing_observable_interface",
    "missing_finite_evaluation_dossier",
    "missing_semantic_contract",
)


def _sha256_bytes(content: bytes) -> str:
    digest = hashlib.sha256()
    digest.update(content)
    return digest.hexdigest()


def _git_head_paths(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "HEAD"],
        cwd=root,
        text=True,
        capture_output=True,
        check=True,
    )
    return set(result.stdout.splitlines())


def _git_head_blob(root: Path, relative: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return result.stdout


def _load_yaml_bytes(content: bytes, *, label: str) -> dict[str, Any]:
    payload = yaml.safe_load(content.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected a YAML mapping: {label}")
    return payload


def _tracked_optional_evidence(
    package: Path,
    task_id: str,
    head_paths: set[str],
) -> dict[str, dict[str, Any]]:
    evidence: dict[str, dict[str, Any]] = {}
    for label, filename in OPTIONAL_EVIDENCE.items():
        path = package / filename
        relative = path.relative_to(ROOT).as_posix()
        present = relative in head_paths
        if present:
            payload = _load_yaml_bytes(
                _git_head_blob(ROOT, relative),
                label=relative,
            )
            declared_task_id = payload.get("task_id")
            if declared_task_id is not None and declared_task_id != task_id:
                raise ValueError(
                    f"{task_id}: {relative} declares task_id={declared_task_id!r}"
                )
        evidence[label] = {
            "present": present,
            "path": relative if present else None,
        }
    return evidence


def _classification(
    *,
    config_count: int,
    observable: bool,
    dossier: bool,
    contract: bool,
) -> str:
    has_config = config_count > 0
    if has_config and contract:
        return "contract_mapping_available"
    if has_config and observable and dossier and not contract:
        return "finite_dossier_available"
    if has_config and not observable and not dossier and not contract:
        return "bounded_config_available"
    if not has_config and not observable and not dossier and not contract:
        return "oracle_only"
    return "evidence_incomplete"


def _next_action(classification: str) -> str:
    return {
        "contract_mapping_available": (
            "Run a deterministic semantic smoke evaluation and audit whether the "
            "contract is sufficient for candidate/oracle comparison."
        ),
        "finite_dossier_available": (
            "Author and review a candidate-to-oracle semantic contract from the "
            "existing observable interface and finite dossier."
        ),
        "bounded_config_available": (
            "Curate an observable interface and finite evaluation dossier before "
            "attempting candidate/oracle semantic comparison."
        ),
        "oracle_only": (
            "Import or derive a source-grounded finite configuration without "
            "adding protocol transition semantics."
        ),
        "evidence_incomplete": (
            "Resolve the inconsistent partial evidence set before evaluation."
        ),
    }[classification]


def _record(
    slate_record: dict[str, Any],
    head_paths: set[str],
) -> dict[str, Any]:
    task_id = slate_record["task_id"]
    manifest_relative = slate_record["manifest_path"]
    if manifest_relative not in head_paths:
        raise ValueError(f"{task_id}: scored manifest is not committed at HEAD")
    manifest = ROOT / manifest_relative
    task = BreadthTask.model_validate(
        _load_yaml_bytes(
            _git_head_blob(ROOT, manifest_relative),
            label=manifest_relative,
        )
    )
    if task.task_id != task_id:
        raise ValueError(f"{task_id}: scored slate and manifest task IDs differ")
    package = manifest.parent

    root_matches = [
        item
        for item in task.local_files
        if item.source_id == "primary"
        and item.role == BreadthFileRole.ROOT
        and item.upstream_path == task.source.root
    ]
    if len(root_matches) != 1:
        raise ValueError(f"{task_id}: expected one imported primary oracle root")
    root_item = root_matches[0]
    root_relative = (package / root_item.local_path).relative_to(ROOT).as_posix()
    if root_relative not in head_paths:
        raise ValueError(f"{task_id}: imported oracle root is not committed at HEAD")
    if _sha256_bytes(_git_head_blob(ROOT, root_relative)) != root_item.sha256:
        raise ValueError(f"{task_id}: committed oracle root hash differs from manifest")

    config_items = {
        item.upstream_path: item
        for item in task.local_files
        if item.source_id == "primary" and item.role == BreadthFileRole.CONFIG
    }
    configs: list[dict[str, str]] = []
    for upstream_path in task.source.configs:
        item = config_items.get(upstream_path)
        if item is None:
            raise ValueError(f"{task_id}: declared config lacks imported evidence")
        local_relative = (package / item.local_path).relative_to(ROOT).as_posix()
        if local_relative not in head_paths:
            raise ValueError(f"{task_id}: imported config is not committed at HEAD")
        if _sha256_bytes(_git_head_blob(ROOT, local_relative)) != item.sha256:
            raise ValueError(f"{task_id}: committed config hash differs from manifest")
        configs.append(
            {
                "upstream_path": upstream_path,
                "local_path": local_relative,
                "sha256": item.sha256,
            }
        )

    optional = _tracked_optional_evidence(package, task_id, head_paths)
    observable = optional["observable_interface"]["present"]
    dossier = optional["finite_evaluation_dossier"]["present"]
    contract = optional["semantic_contract"]["present"]
    classification = _classification(
        config_count=len(configs),
        observable=observable,
        dossier=dossier,
        contract=contract,
    )
    blockers: list[str] = []
    if not configs:
        blockers.append("missing_imported_config")
    if not observable:
        blockers.append("missing_observable_interface")
    if not dossier:
        blockers.append("missing_finite_evaluation_dossier")
    if not contract:
        blockers.append("missing_semantic_contract")

    return {
        "task_id": task_id,
        "domain": task.domain.value,
        "category": task.category.value,
        "manifest_path": manifest_relative,
        "classification": classification,
        "evidence": {
            "imported_oracle_root": {
                "present": True,
                "upstream_path": task.source.root,
                "local_path": root_relative,
                "sha256": root_item.sha256,
            },
            "imported_configs": {
                "count": len(configs),
                "files": configs,
            },
            **optional,
        },
        "semantic_blockers": blockers,
        "release_blockers": (
            ["license_pending_private_calibration_only"]
            if task.source.license.identifier == PROVISIONAL_LICENSE
            else []
        ),
        "next_action": _next_action(classification),
    }


def validate_inventory(data: dict[str, Any]) -> None:
    records = data["tasks"]
    task_ids = [record["task_id"] for record in records]
    if len(records) != EXPECTED_TASKS:
        raise ValueError(f"expected {EXPECTED_TASKS} task records")
    if task_ids != sorted(task_ids) or len(task_ids) != len(set(task_ids)):
        raise ValueError("task records must be uniquely sorted by task_id")
    if any(not record["evidence"]["imported_oracle_root"]["present"] for record in records):
        raise ValueError("every scored task must have an imported oracle root")

    classes = Counter(record["classification"] for record in records)
    blockers = Counter(
        blocker for record in records for blocker in record["semantic_blockers"]
    )
    release_blockers = Counter(
        blocker for record in records for blocker in record["release_blockers"]
    )
    expected_summary = {
        "tasks": len(records),
        "by_classification": {
            label: classes[label] for label in CLASS_ORDER if classes[label]
        },
        "semantic_blockers": {
            label: blockers[label] for label in BLOCKER_ORDER if blockers[label]
        },
        "release_blockers": dict(sorted(release_blockers.items())),
    }
    if data["summary"] != expected_summary:
        raise ValueError("inventory summary does not match task records")


def build_inventory(root: Path = ROOT) -> dict[str, Any]:
    if root != ROOT:
        raise ValueError("alternate roots are not supported by this repository builder")
    head_paths = _git_head_paths(root)
    slate_relative = SLATE.relative_to(root).as_posix()
    if slate_relative not in head_paths:
        raise ValueError("scored slate must be committed at HEAD")
    slate_blob = _git_head_blob(root, slate_relative)
    slate = _load_yaml_bytes(slate_blob, label=slate_relative)
    slate_records = slate.get("tasks")
    if not isinstance(slate_records, list) or len(slate_records) != EXPECTED_TASKS:
        raise ValueError("scored slate does not contain exactly 150 tasks")

    records = [
        _record(record, head_paths)
        for record in sorted(slate_records, key=lambda item: item["task_id"])
    ]
    classes = Counter(record["classification"] for record in records)
    blockers = Counter(
        blocker for record in records for blocker in record["semantic_blockers"]
    )
    release_blockers = Counter(
        blocker for record in records for blocker in record["release_blockers"]
    )
    data = {
        "schema_version": "1.0",
        "inventory_version": "semantic-evidence-150-v1",
        "generated_at": GENERATED_AT,
        "source_slate": {
            "path": slate_relative,
            "sha256": _sha256_bytes(slate_blob),
            "slate_version": slate["slate_version"],
        },
        "policy": {
            "basis": (
                "Committed HEAD package evidence only: imported oracle root, "
                "imported declared configurations, observable interface, finite "
                "evaluation dossier, and semantic contract."
            ),
            "non_claim": (
                "Classification is evidence maturity, not proof of correctness, "
                "semantic-gate readiness, task difficulty, or official admission."
            ),
            "no_execution": (
                "The builder reads and hashes committed files; it does not run "
                "SANY, TLC, agents, or candidate/oracle comparisons."
            ),
        },
        "summary": {
            "tasks": len(records),
            "by_classification": {
                label: classes[label] for label in CLASS_ORDER if classes[label]
            },
            "semantic_blockers": {
                label: blockers[label] for label in BLOCKER_ORDER if blockers[label]
            },
            "release_blockers": dict(sorted(release_blockers.items())),
        },
        "tasks": records,
    }
    validate_inventory(data)
    return data


def render_inventory(data: dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    rendered = render_inventory(build_inventory())
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
        ):
            print(
                f"semantic-readiness inventory drift: regenerate {args.output}",
                file=sys.stderr,
            )
            return 1
        print(f"semantic-readiness inventory is current: {args.output}")
        return 0
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
