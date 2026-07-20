from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-sany-export-next8-v2.json"
EXPECTED = [
    "crash-fault-folklore-broadcast",
    "lamport-clocked-mutual-exclusion",
    "cigarette-smokers-synchronization",
    "distributed-spanning-tree",
    "parallel-misra-reachability",
    "disruptor-spmc-apalache",
    "one-communication-step-consensus",
    "disruptor-mpmc-apalache",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("sany_export_next8", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sany_export_next8_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert [item["task_id"] for item in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 8,
        "by_classification": {
            "infrastructure_error": 6,
            "timeout": 2,
        },
    }
    assert report["execution"]["sany_operator_export_preflight"] is True
    assert report["selection"]["operator_export_candidate_rank_limit"] == 21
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


def test_sany_export_next8_freezes_timeouts_and_config_failures() -> None:
    tasks = {
        item["task_id"]: item
        for item in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    for task_id in {
        "crash-fault-folklore-broadcast",
        "lamport-clocked-mutual-exclusion",
    }:
        assert tasks[task_id]["classification"] == "timeout"
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            for direction in tasks[task_id]["directions"].values()
        )

    expected_fragments = {
        "cigarette-smokers-synchronization": "OffersVal",
        "distributed-spanning-tree": "rootVal",
        "parallel-misra-reachability": "RootVal",
        "one-communication-step-consensus": "BottomVal",
        "disruptor-spmc-apalache": "configuration file at line 8",
        "disruptor-mpmc-apalache": "configuration file at line 8",
    }
    for task_id, fragment in expected_fragments.items():
        task = tasks[task_id]
        assert task["classification"] == "infrastructure_error"
        assert all(
            fragment in direction["diagnostic"]["tlc_stdout_tail"]
            for direction in task["directions"].values()
        )
