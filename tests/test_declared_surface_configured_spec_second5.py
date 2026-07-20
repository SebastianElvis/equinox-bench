from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-configured-spec-second5-v1.json"
EXPECTED = [
    "safra-asynchronous-termination",
    "bosco-one-step-core",
    "disruptor-mpmc",
    "two-phase-commit-protocol",
    "herlihy-wing-prophecy-queue",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("configured_spec_second5", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_configured_spec_second5_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert [task["task_id"] for task in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 5,
        "by_classification": {
            "infrastructure_error": 1,
            "pass": 1,
            "timeout": 3,
        },
    }
    assert report["execution"]["audited_configured_spec_alias_retry"] is True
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


def test_configured_spec_second5_freezes_pass_timeout_and_infrastructure() -> None:
    tasks = {
        task["task_id"]: task
        for task in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    commit = tasks["two-phase-commit-protocol"]
    assert commit["classification"] == "pass"
    for direction in commit["directions"].values():
        assert (
            direction["states_generated"],
            direction["distinct_states"],
            direction["depth"],
        ) == (1434, 288, 11)

    for task_id in {
        "bosco-one-step-core",
        "disruptor-mpmc",
        "herlihy-wing-prophecy-queue",
    }:
        assert tasks[task_id]["classification"] == "timeout"
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            for direction in tasks[task_id]["directions"].values()
        )

    safra = tasks["safra-asynchronous-termination"]
    assert safra["classification"] == "infrastructure_error"
    assert all(
        direction["verdict"] is None
        for direction in safra["directions"].values()
    )
