#!/usr/bin/env python3
"""Classify every scored task still lacking a semantic contract.

The audit is deliberately syntactic and provenance-preserving.  It only
recognizes operator/configuration evidence already present in immutable
upstream imports; it never creates protocol transitions or finite scopes.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "registry" / "contract-scaffolding-audit.yaml"
OUTPUT = ROOT / "registry" / "next-semantic-binding-audit.yaml"
sys.path.insert(0, str(ROOT / "scripts"))
import run_declared_surface_gold_probe as probe  # noqa: E402


def _load_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected YAML mapping: {path}")
    return payload


def _tracked_probe_history(root: Path) -> dict[str, list[dict[str, str]]]:
    output = subprocess.check_output(
        ["git", "ls-files", "-z", "registry/declared-surface-*.json"],
        cwd=root,
    )
    paths = sorted(item for item in output.decode().split("\0") if item)
    history: dict[str, list[dict[str, str]]] = defaultdict(list)
    for relative in paths:
        payload = json.loads((root / relative).read_text(encoding="utf-8"))
        for task in payload.get("tasks", []):
            history[task["task_id"]].append(
                {"report": relative, "outcome": task["classification"]}
            )
    return history


def _error(callable_: Any, candidate: dict[str, Any]) -> str | None:
    try:
        callable_(candidate)
    except ValueError as error:
        prefix = f"{candidate['task_id']}: "
        message = str(error)
        return message[len(prefix) :] if message.startswith(prefix) else message
    return None


def _candidate(record: dict[str, Any], config: dict[str, Any], size: int) -> dict[str, Any]:
    return {
        "task_id": record["task_id"],
        "domain": record["domain"],
        "manifest_path": record["manifest_path"],
        "package_path": str(Path(record["manifest_path"]).parent),
        "source_path": record["root"]["local_path"],
        "source_bytes": size,
        "source_sha256": record["root"]["sha256"],
        "module_name": record["root"]["module_name"],
        "constants": record["declared_surface"]["constants"],
        "variables": record["declared_surface"]["variables"],
        "config_local_path": config["local_path"],
        "config_upstream_path": config["upstream_path"],
        "config_sha256": config["sha256"],
    }


def build(root: Path = ROOT) -> dict[str, Any]:
    source = _load_yaml(root / AUDIT.relative_to(ROOT))
    history = _tracked_probe_history(root)
    tasks: list[dict[str, Any]] = []
    for record in source["tasks"]:
        if record["semantic_contract_evidence"]["present"]:
            continue
        manifest = _load_yaml(root / record["manifest_path"])
        configs = probe.imported_configs(manifest)
        source_bytes = (root / record["root"]["local_path"]).read_bytes()
        textual = probe.has_init_next(source_bytes)
        alias_error = binding_error = None
        if configs:
            candidate = _candidate(record, configs[0], len(source_bytes))
            alias_error = _error(probe.infer_audited_configured_spec_aliases, candidate)
            binding_error = _error(probe.infer_audited_config_bindings, candidate)

        exact_alias = alias_error is None and not textual and bool(configs)
        exact_bindings = binding_error is None and bool(configs)
        attempted = history.get(record["task_id"], [])
        if not configs:
            group = "blocked_missing_upstream_config"
        elif textual and exact_bindings:
            if record["classification"] == probe.CLASSIFICATION:
                group = "retry_exact_direct_root"
            else:
                group = "align_prompt_then_exact_direct_root"
        elif exact_alias and exact_bindings:
            group = "retry_exact_configured_alias"
        elif textual or exact_alias:
            group = "config_binding_adapter_gap"
        else:
            group = "operator_resolution_adapter_gap"
        tasks.append(
            {
                "task_id": record["task_id"],
                "domain": record["domain"],
                "category": record["category"],
                "surface_classification": record["classification"],
                "source_bytes": len(source_bytes),
                "imported_config_count": len(configs),
                "textual_root_init_next": textual,
                "configured_spec_alias_exact": exact_alias,
                "config_bindings_exact": exact_bindings,
                "group": group,
                "prior_tracked_probes": attempted,
                "adapter_diagnostics": {
                    "configured_spec_alias": alias_error,
                    "config_bindings": binding_error,
                },
            }
        )

    tasks.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    by_group = Counter(item["group"] for item in tasks)
    by_domain = Counter(item["domain"] for item in tasks)

    def select(group: str, *, unattempted: bool = False) -> list[str]:
        return [
            item["task_id"]
            for item in tasks
            if item["group"] == group
            and (not unattempted or not item["prior_tracked_probes"])
        ]

    batches = [
        {
            "priority": 1,
            "name": "prompt_alignment_then_exact_direct_probe",
            "task_ids": select("align_prompt_then_exact_direct_root", unattempted=True),
            "reason": (
                "Untouched roots already have exact upstream Init/Next and exact "
                "upstream config bindings; align the NL observable API before probing."
            ),
        },
        {
            "priority": 2,
            "name": "operator_resolution_preflight",
            "task_ids": select("operator_resolution_adapter_gap", unattempted=True),
            "reason": (
                "Run the existing source-grounded SANY export preflight in source-size "
                "order; retain only uniquely exported Init/Next and inferred state."
            ),
        },
        {
            "priority": 3,
            "name": "config_binding_adapter_audit",
            "task_ids": select("config_binding_adapter_gap"),
            "reason": (
                "Resolve only recurrent parser/binding defects from immutable source and "
                "config evidence; do not synthesize replacements."
            ),
        },
        {
            "priority": 4,
            "name": "exact_large_state_retries",
            "task_ids": select("retry_exact_direct_root")
            + select("retry_exact_configured_alias"),
            "reason": (
                "Operator and config mappings are exact, but tracked probes already "
                "mostly timeout; retry only when a smaller upstream config is imported."
            ),
        },
    ]
    for batch in batches:
        batch["count"] = len(batch["task_ids"])
        selected = {item["task_id"]: item for item in tasks}
        batch["by_domain"] = dict(
            sorted(Counter(selected[item]["domain"] for item in batch["task_ids"]).items())
        )
        batch["by_category"] = dict(
            sorted(Counter(selected[item]["category"] for item in batch["task_ids"]).items())
        )

    return {
        "schema_version": "1.0",
        "audit_version": "next-semantic-binding-v1",
        "generated_at": date.today().isoformat(),
        "source_audit": AUDIT.relative_to(ROOT).as_posix(),
        "policy": {
            "upstream_only": True,
            "handwritten_transition_systems": False,
            "tracked_probe_reports_only": True,
            "ordering": ["source_bytes", "task_id"],
            "non_claim": (
                "Static binding triage only; exact evidence still requires semantic "
                "identity execution and normal promotion checks."
            ),
        },
        "summary": {
            "tasks_without_contract": len(tasks),
            "by_domain": dict(sorted(by_domain.items())),
            "by_group": dict(sorted(by_group.items())),
        },
        "recommended_batches": batches,
        "tasks": tasks,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = yaml.safe_dump(build(), sort_keys=False, width=100)
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit(f"stale generated audit: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
