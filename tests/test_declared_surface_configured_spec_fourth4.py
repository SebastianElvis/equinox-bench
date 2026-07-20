from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-configured-spec-fourth4-v1.json"
EXPECTED = [
    "paxos-commit-protocol",
    "lock-history-prophecy-refinement",
    "cartesi-preemptive-batch-recovery",
    "unreliable-failure-detector",
]


def test_configured_spec_fourth4_report_is_exact_and_valid() -> None:
    spec = importlib.util.spec_from_file_location("configured_spec_fourth4", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert [task["task_id"] for task in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 4,
        "by_classification": {"pass": 1, "timeout": 3},
    }
    assert report["official_pass"] is None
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


def test_configured_spec_fourth4_freezes_pass_and_timeouts() -> None:
    tasks = {
        task["task_id"]: task
        for task in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    passed = tasks["lock-history-prophecy-refinement"]
    assert passed["classification"] == "pass"
    for direction in passed["directions"].values():
        assert (
            direction["states_generated"],
            direction["distinct_states"],
            direction["depth"],
        ) == (69, 28, 10)
    for task_id in {
        "paxos-commit-protocol",
        "cartesi-preemptive-batch-recovery",
        "unreliable-failure-detector",
    }:
        assert tasks[task_id]["classification"] == "timeout"
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            for direction in tasks[task_id]["directions"].values()
        )
