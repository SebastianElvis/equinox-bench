from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/declared-surface-phantom-rcu-pluscal-v1.json"
TASK = ROOT / "breadth-tasks/phantom-read-copy-update-memory-safety"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_phantom_rcu_preflight_is_exact_and_promoted() -> None:
    assert _sha256(REPORT) == (
        "4c0eeefa986cdaca0a59ecfaeb5b3b879eaaac1a275f2ca912065e41166c243c"
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {"tasks": 1, "by_classification": {"pass": 1}}
    task = report["tasks"][0]
    assert task["task_id"] == "phantom-read-copy-update-memory-safety"
    assert task["classification"] == "pass"
    assert task["semantic_pass"] is True
    assert task["variables"] == [
        "Sections",
        "Threads",
        "Operations",
        "pc",
        "ThreadOperationId",
    ]
    assert task["inherited_constant_bindings"] == {
        "OperationCount": "2",
        "SectionCount": "2",
        "ThreadCount": "2",
    }
    for direction in task["directions"].values():
        assert direction == {
            "verdict": "pass",
            "duration_seconds": direction["duration_seconds"],
            "states_generated": 1_369_630,
            "distinct_states": 311_988,
            "depth": 56,
        }
        assert direction["duration_seconds"] < 15

    contract = yaml.safe_load((TASK / "semantic-contract.yaml").read_text())
    assert contract["oracle_module"] == "MCReadCopyUpdate_MemorySafety"
    assert contract["variables"] == task["variables"]
    assert _sha256(TASK / "semantic-contract.yaml") == (
        "8ee177b50a59274dcf578ae3d7db43dae9c695fc141f7aac9b33722545aaae13"
    )
    assert _sha256(TASK / "semantic-small.cfg") == (
        "86e9651da1f78cd880e3d3dcd79c9320ad737391d0505ea5d487f2b674562445"
    )
