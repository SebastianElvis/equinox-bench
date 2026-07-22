#!/usr/bin/env python3
"""Promote the frozen Kame orphan-chain exact identity task-locally."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "kame-separate-counts-orphan-chain"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
FROZEN = ROOT / "registry/declared-surface-kame-separate-counts-orphan-chain-exact-config-v1.json"
IDENTITY = PACKAGE / "exact-source-identity.json"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
FROZEN_SHA256 = "b49578acdcfe9435e24ee1029677501dd21dc31f996b5b3cad2bb47d2000c27e"


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def frozen_bytes() -> bytes:
    content = FROZEN.read_bytes()
    require(sha256(content) == FROZEN_SHA256, "frozen exact report hash differs")
    report = json.loads(content)
    tasks = report.get("tasks")
    require(isinstance(tasks, list) and len(tasks) == 1, "frozen report task count differs")
    task = tasks[0]
    require(
        task.get("task_id") == TASK_ID
        and task.get("classification") == "pass"
        and task.get("semantic_pass") is True,
        "frozen exact identity did not pass",
    )
    require(
        all(
            item.get("verdict") == "pass"
            and item.get("distinct_states") == 1944
            and item.get("depth") == 14
            for item in task.get("directions", {}).values()
        ),
        "frozen identity directions differ",
    )
    require(task.get("official_pass", "missing") is None, "frozen identity contains an official pass")
    return content


def dossier_payload() -> dict[str, Any]:
    payload = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    require(
        isinstance(payload, dict) and payload.get("task_id") == TASK_ID,
        "finite dossier identity differs",
    )
    payload["evidence"]["gold_report"] = {
        "path": IDENTITY.relative_to(ROOT).as_posix(),
        "sha256": FROZEN_SHA256,
        "probe_version": "declared-surface-kame-separate-counts-orphan-chain-exact-config-v1",
    }
    require(
        payload.get("claims")
        == {
            "bounded_bidirectional_equivalence": True,
            "unbounded_equivalence": False,
            "official_benchmark_pass": None,
        },
        "finite dossier claims differ",
    )
    return payload


def dossier_bytes() -> bytes:
    return yaml.safe_dump(dossier_payload(), sort_keys=False, width=120).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    identity = frozen_bytes()
    dossier = dossier_bytes()
    if args.check:
        if not IDENTITY.is_file() or IDENTITY.read_bytes() != identity:
            raise SystemExit(f"stale exact identity: {IDENTITY.relative_to(ROOT)}")
        if DOSSIER.read_bytes() != dossier:
            raise SystemExit(f"stale finite dossier: {DOSSIER.relative_to(ROOT)}")
        return 0
    IDENTITY.write_bytes(identity)
    DOSSIER.write_bytes(dossier)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
