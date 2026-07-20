from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-configured-spec-third4-v1.json"
EXPECTED = [
    "multiple-consumer-single-producer-queue",
    "hazmat-secret-store-recovery",
    "ccf-consistency-generic",
    "lock-based-linked-list-queue",
]


def test_configured_spec_third4_report_is_exact_and_valid() -> None:
    spec = importlib.util.spec_from_file_location("configured_spec_third4", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert [task["task_id"] for task in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 4,
        "by_classification": {"pass": 2, "timeout": 2},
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


def test_configured_spec_third4_freezes_passes_and_timeouts() -> None:
    tasks = {
        task["task_id"]: task
        for task in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    expected_states = {
        "multiple-consumer-single-producer-queue": (394311, 78347, 49),
        "hazmat-secret-store-recovery": (89028, 17002, 29),
    }
    for task_id, expected in expected_states.items():
        assert tasks[task_id]["classification"] == "pass"
        for direction in tasks[task_id]["directions"].values():
            assert (
                direction["states_generated"],
                direction["distinct_states"],
                direction["depth"],
            ) == expected
    for task_id in {"ccf-consistency-generic", "lock-based-linked-list-queue"}:
        assert tasks[task_id]["classification"] == "timeout"
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            for direction in tasks[task_id]["directions"].values()
        )
