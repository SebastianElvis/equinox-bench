from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-sany-export-binding-retry-v2.json"
EXPECTED = [
    "lamport-bakery-model-checker",
    "lamport-fast-mutual-exclusion",
    "boulangerie-model-checker",
    "ringmaster-checkpoint-coordination",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("sany_binding_retry", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sany_binding_retry_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert [item["task_id"] for item in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 4,
        "by_classification": {
            "infrastructure_error": 1,
            "pass": 1,
            "timeout": 2,
        },
    }
    assert report["execution"]["audited_config_binding_retry"] is True
    assert report["selection"]["frozen_task_ids"] == EXPECTED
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


def test_sany_binding_retry_freezes_pass_timeout_and_wrapper_gap() -> None:
    tasks = {
        item["task_id"]: item
        for item in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    bakery = tasks["lamport-bakery-model-checker"]
    assert bakery["classification"] == "pass"
    for direction in bakery["directions"].values():
        assert (
            direction["verdict"],
            direction["states_generated"],
            direction["distinct_states"],
            direction["depth"],
        ) == ("pass", 12962, 2303, 39)

    for task_id in {
        "lamport-fast-mutual-exclusion",
        "boulangerie-model-checker",
    }:
        assert tasks[task_id]["classification"] == "timeout"
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            for direction in tasks[task_id]["directions"].values()
        )

    ringmaster = tasks["ringmaster-checkpoint-coordination"]
    assert ringmaster["classification"] == "infrastructure_error"
    for direction in ringmaster["directions"].values():
        diagnostic = direction["diagnostic"]
        assert direction["verdict"] == "infrastructure_error"
        assert diagnostic["sany_exit_code"] == 0
        assert diagnostic["tlc_exit_code"] == 151
        assert (
            "identifier LogIndex does not appear in the specification"
            in diagnostic["tlc_stdout_tail"]
        )
