from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-sany-export-next8-binding-retry-v2.json"
EXPECTED = [
    "cigarette-smokers-synchronization",
    "distributed-spanning-tree",
    "parallel-misra-reachability",
    "disruptor-spmc-apalache",
    "one-communication-step-consensus",
    "disruptor-mpmc-apalache",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("ap_binding_retry", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ap_binding_retry_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert [task["task_id"] for task in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 6,
        "by_classification": {
            "infrastructure_error": 2,
            "pass": 3,
            "timeout": 1,
        },
    }
    assert report["execution"]["audited_config_binding_retry"] is True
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


def test_ap_binding_retry_freezes_passes_timeout_and_infrastructure() -> None:
    tasks = {
        task["task_id"]: task
        for task in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    expected_states = {
        "cigarette-smokers-synchronization": (21, 6, 2),
        "distributed-spanning-tree": (396, 26, 9),
        "parallel-misra-reachability": (6868, 2094, 24),
    }
    for task_id, expected in expected_states.items():
        assert tasks[task_id]["classification"] == "pass"
        for direction in tasks[task_id]["directions"].values():
            assert (
                direction["states_generated"],
                direction["distinct_states"],
                direction["depth"],
            ) == expected

    consensus = tasks["one-communication-step-consensus"]
    assert consensus["classification"] == "timeout"
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 60
        for direction in consensus["directions"].values()
    )
    for task_id in {"disruptor-spmc-apalache", "disruptor-mpmc-apalache"}:
        assert tasks[task_id]["classification"] == "infrastructure_error"
        for direction in tasks[task_id]["directions"].values():
            assert direction["diagnostic"]["sany_exit_code"] == 0
            assert direction["diagnostic"]["tlc_exit_code"] == 255
            assert (
                "configuration file at line 8"
                in direction["diagnostic"]["tlc_stdout_tail"]
            )
