#!/usr/bin/env python3
"""Promote the frozen synchronous-termination identity report task-locally."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "synchronous-termination-abstraction"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
FROZEN = ROOT / "registry/declared-surface-synchronous-termination-abstraction-exact-config-v1.json"
IDENTITY = PACKAGE / "exact-source-identity.json"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
FROZEN_SHA256 = "57e74844159a1752fff92427cbb8856e3acb5950f8a864888e6bf3fe113d76b3"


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
    require(task.get("task_id") == TASK_ID and task.get("classification") == "pass"
            and task.get("semantic_pass") is True, "frozen exact identity did not pass")
    require(all(item.get("verdict") == "pass" and item.get("distinct_states") == 129
                for item in task.get("directions", {}).values()), "frozen identity directions differ")
    require(task.get("official_pass", "missing") is None, "frozen identity contains an official pass")
    return content


def dossier_payload() -> dict[str, Any]:
    payload = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    require(isinstance(payload, dict) and payload.get("task_id") == TASK_ID,
            "finite dossier identity differs")
    gold = payload.get("evidence", {}).get("gold_report", {})
    gold.update({
        "path": IDENTITY.relative_to(ROOT).as_posix(),
        "sha256": FROZEN_SHA256,
        "probe_version": "declared-surface-synchronous-termination-abstraction-exact-config-v1",
    })
    require(payload.get("claims") == {
        "bounded_bidirectional_equivalence": True,
        "unbounded_equivalence": False,
        "official_benchmark_pass": None,
    }, "finite dossier claims differ")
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
