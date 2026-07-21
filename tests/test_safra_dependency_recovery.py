from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from tla_agent_bench.breadth import validate_breadth_task


ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "breadth-tasks/safra-asynchronous-termination"
REPORT = ROOT / "registry/declared-surface-upstream-small-safra-v1.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_safra_missing_functions_diagnostic_is_frozen() -> None:
    assert _sha256(REPORT) == (
        "63a68c7d71cd5462a187b816c1d8641b0fe39fc8a66169274180dc8be2ba3005"
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    task = report["tasks"][0]
    assert task["task_id"] == "safra-asynchronous-termination"
    assert task["semantic_pass"] is None
    assert all(
        "Cannot find source file for module Functions" in direction["diagnostic"][
            "sany_stdout_tail"
        ]
        for direction in task["directions"].values()
    )


def test_safra_package_pins_complete_functions_dependency() -> None:
    manifest_path = TASK / "breadth-task.yaml"
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    source = manifest["source"]["external_sources"][0]
    assert source["repository"] == "https://github.com/tlaplus/CommunityModules"
    assert source["commit"] == "a20cc8eb2ee6e7140848ca511040cf283e9d7256"
    expected = {
        "upstream/external/community-modules/LICENSE": (
            "f93a9309b13244337f55615e5b441ff00b124a1cd83c2f55924ba08fb0be42c7"
        ),
        "upstream/external/community-modules/modules/Folds.tla": (
            "aa59063fd600bb640b2ae24dc85ef770277ef5bf7955092b76b8b471790086da"
        ),
        "upstream/external/community-modules/modules/Functions.tla": (
            "b54ff63b7c76c327525c17c188d5f9f5e53d92f3fd701f5e2ba54f0f54391063"
        ),
    }
    for relative, digest in expected.items():
        assert _sha256(TASK / relative) == digest
    _, validation = validate_breadth_task(manifest_path)
    assert validation["valid"] is True
