from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-configured-spec-first10-v1.json"
EXPECTED = [
    "ccf-multi-node-consistency",
    "asyncio-lock-canceled-waiter-bug",
    "asyncio-lock-canceled-waiter-fix",
    "aiorwlock-current-production",
    "asynchronous-termination-abstraction",
    "voucher-transaction-lifecycle",
    "asynchronous-byzantine-agreement",
    "poison-pill-blocking-queue",
    "simplified-fast-paxos",
    "disruptor-spmc",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("configured_spec_first10", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_configured_spec_first10_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert [task["task_id"] for task in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 10,
        "by_classification": {"pass": 6, "timeout": 4},
    }
    assert report["execution"]["audited_config_binding_retry"] is True
    assert report["execution"]["audited_configured_spec_alias_retry"] is True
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


def test_configured_spec_first10_freezes_passes_and_timeouts() -> None:
    tasks = {
        task["task_id"]: task
        for task in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    expected_states = {
        "ccf-multi-node-consistency": (5442490, 1546226, 15),
        "asyncio-lock-canceled-waiter-bug": (324, 116, 7),
        "asyncio-lock-canceled-waiter-fix": (312, 110, 7),
        "aiorwlock-current-production": (52, 17, 5),
        "voucher-transaction-lifecycle": (257, 64, 7),
        "poison-pill-blocking-queue": (5005559, 977598, 15),
    }
    for task_id, expected in expected_states.items():
        assert tasks[task_id]["classification"] == "pass"
        for direction in tasks[task_id]["directions"].values():
            assert (
                direction["states_generated"],
                direction["distinct_states"],
                direction["depth"],
            ) == expected

    for task_id in {
        "asynchronous-termination-abstraction",
        "asynchronous-byzantine-agreement",
        "simplified-fast-paxos",
        "disruptor-spmc",
    }:
        assert tasks[task_id]["classification"] == "timeout"
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            for direction in tasks[task_id]["directions"].values()
        )
