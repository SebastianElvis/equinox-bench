#!/usr/bin/env python3
"""Freeze Safra's exact upstream N=3 configuration as a probe input."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "registry/upstream-smaller-config-audit-v3.json"
TASK_ID = "safra-asynchronous-termination"
SOURCE_REPORT = ROOT / "registry/declared-surface-configured-spec-second5-v1.json"
LARGE_CONFIG = "specifications/ewd998/EWD998.cfg"
SMALL_CONFIG = "specifications/ewd998/EWD998Small.cfg"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected mapping: {path}")
    return value


def config_constant_and_spec(text: str) -> tuple[int, str]:
    n = re.findall(r"(?m)^\s*N\s*=\s*([0-9]+)\s*$", text)
    spec = re.findall(
        r"(?m)^\s*SPECIFICATION\s*\n\s*([A-Za-z][A-Za-z0-9_]*)\s*$",
        text,
    )
    if len(n) != 1 or len(spec) != 1:
        raise ValueError("config must contain exactly one N and SPECIFICATION")
    return int(n[0]), spec[0]


def build() -> dict[str, Any]:
    report = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    matches = [item for item in report["tasks"] if item["task_id"] == TASK_ID]
    if len(matches) != 1 or matches[0]["classification"] != "infrastructure_error":
        raise ValueError("expected one frozen pre-binding infrastructure record")
    source_task = matches[0]
    manifest_path = ROOT / source_task["manifest_path"]
    manifest = load_yaml(manifest_path)
    package = manifest_path.parent
    configs = {
        item["upstream_path"]: item
        for item in manifest["local_files"]
        if item.get("role") == "config"
    }
    before = configs[LARGE_CONFIG]
    after = configs[SMALL_CONFIG]
    before_path = package / before["local_path"]
    after_path = package / after["local_path"]
    if sha256(before_path) != before["sha256"] or sha256(after_path) != after["sha256"]:
        raise ValueError("pinned configuration hash drift")
    before_n, before_spec = config_constant_and_spec(before_path.read_text())
    after_n, after_spec = config_constant_and_spec(after_path.read_text())
    if (before_n, after_n, before_spec, after_spec) != (4, 3, "Spec", "Spec"):
        raise ValueError("Safra scope reduction or transition entrypoint drift")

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
    source = manifest["source"]

    def immutable_url(path: str) -> str:
        return f"{source['repository']}/blob/{source['commit']}/{path}"

    return {
        "schema_version": "3.0",
        "generated_at": "2026-07-21",
        "policy": {
            "same_transition_relation": "same immutable root and Spec entrypoint",
            "scope": "strict N reduction copied from a pinned upstream config",
            "no_invented_assignments": True,
            "checked_properties_do_not_define_transition_relation": True,
        },
        "summary": {"audited": 1, "exact_smaller": 1},
        "tasks": [frozen],
        "proofs": [
            {
                "task_id": TASK_ID,
                "root_transition_module": {
                    "upstream_path": source["root"],
                    "local_path": source_task["source_path"],
                    "sha256": source_task["source_sha256"],
                    "immutable_url": immutable_url(source["root"]),
                },
                "configured_entrypoint_before": {
                    "kind": "SPECIFICATION",
                    "operator": before_spec,
                },
                "configured_entrypoint_after": {
                    "kind": "SPECIFICATION",
                    "operator": after_spec,
                },
                "same_transition_entrypoint": True,
                "timed_out_or_failed_config": {
                    **before,
                    "immutable_url": immutable_url(LARGE_CONFIG),
                },
                "smaller_config": {
                    **after,
                    "immutable_url": immutable_url(SMALL_CONFIG),
                },
                "strict_finite_scope_reduction": {
                    "dimension": "N",
                    "from_cardinality": before_n,
                    "to_cardinality": after_n,
                    "preserved": {"specification": "Spec"},
                },
                "source_diagnostic_report": {
                    "path": SOURCE_REPORT.relative_to(ROOT).as_posix(),
                    "sha256": sha256(SOURCE_REPORT),
                    "classification": source_task["classification"],
                },
            }
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = json.dumps(build(), indent=2, sort_keys=True) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("upstream smaller-config v3 audit is stale")
    else:
        OUTPUT.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
