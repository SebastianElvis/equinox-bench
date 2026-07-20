from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-config-binding-retry-v1.json"
EXPECTED = [
    "pingcap-distributed-transaction",
    "bookkeeper-ledger-recovery",
    "dfinity-ckbtc",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("config_binding_report", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_config_binding_retry_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert [item["task_id"] for item in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 3,
        "by_classification": {
            "infrastructure_error": 1,
            "timeout": 2,
        },
    }
    assert report["execution"]["audited_config_binding_retry"] is True
    assert report["selection"]["frozen_task_ids"] == EXPECTED
    assert report["official_pass"] is None
    assert all(item["official_pass"] is None for item in report["tasks"])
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


def test_config_binding_retry_freezes_timeout_and_source_failure() -> None:
    tasks = {
        item["task_id"]: item
        for item in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    for task_id in {
        "pingcap-distributed-transaction",
        "bookkeeper-ledger-recovery",
    }:
        assert tasks[task_id]["classification"] == "timeout"
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            and direction["diagnostic"]["sany_exit_code"] == 0
            and direction["diagnostic"]["tlc_exit_code"] is None
            for direction in tasks[task_id]["directions"].values()
        )

    ckbtc = tasks["dfinity-ckbtc"]
    assert ckbtc["classification"] == "infrastructure_error"
    for direction in ckbtc["directions"].values():
        diagnostic = direction["diagnostic"]
        assert direction["verdict"] == "infrastructure_error"
        assert diagnostic["sany_exit_code"] == 0
        assert diagnostic["tlc_exit_code"] == 75
        assert direction["states_generated"] == 1
        assert direction["distinct_states"] == 1
        assert "TLC was unable to fingerprint" in diagnostic["tlc_stdout_tail"]
        assert "Attempted to compare record:" in diagnostic["tlc_stdout_tail"]
        assert "with non-record\n0" in diagnostic["tlc_stdout_tail"]
