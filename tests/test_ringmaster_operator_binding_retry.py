from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-ringmaster-operator-binding-retry-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("ringmaster_retry", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ringmaster_operator_binding_retry_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    task = report["tasks"][0]
    assert task["task_id"] == "ringmaster-checkpoint-coordination"
    assert task["exported_operator_substitutions"] == {
        "LogIndex": "MCLogIndex",
        "Nat": "MCNat",
    }
    assert task["official_pass"] is None
    for direction in task["directions"].values():
        assert direction["verdict"] == "infrastructure_error"
        assert direction["states_generated"] == 801101
        assert direction["distinct_states"] == 69806
        assert direction["diagnostic"]["sany_exit_code"] == 0
        assert direction["diagnostic"]["tlc_exit_code"] == 75
        assert "41152 states left on queue" in direction["diagnostic"]["tlc_stdout_tail"]
    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--output",
            str(REPORT),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
