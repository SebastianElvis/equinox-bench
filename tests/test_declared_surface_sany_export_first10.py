from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-sany-export-first10-v1.json"
EXPECTED = [
    "lamport-bakery-model-checker",
    "lamport-fast-mutual-exclusion",
    "chang-roberts-ring-election-checker",
    "boulangerie-model-checker",
    "synchronous-termination-apalache-instance",
    "ewd840-apalache-instance",
    "yoyo-election-without-pruning",
    "yoyo-election-with-pruning",
    "bosco-byzantine-consensus",
    "ringmaster-checkpoint-coordination",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("sany_export_report", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sany_export_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert [item["task_id"] for item in report["tasks"]] == EXPECTED
    assert report["summary"] == {
        "tasks": 10,
        "by_classification": {
            "infrastructure_error": 4,
            "pass": 5,
            "timeout": 1,
        },
    }
    assert report["execution"]["sany_operator_export_preflight"] is True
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


def test_sany_export_report_freezes_passes_timeouts_and_infrastructure() -> None:
    tasks = {
        item["task_id"]: item
        for item in json.loads(REPORT.read_text(encoding="utf-8"))["tasks"]
    }
    passes = {
        task_id
        for task_id, item in tasks.items()
        if item["classification"] == "pass"
    }
    assert passes == {
        "chang-roberts-ring-election-checker",
        "synchronous-termination-apalache-instance",
        "ewd840-apalache-instance",
        "yoyo-election-without-pruning",
        "yoyo-election-with-pruning",
    }
    expected_states = {
        "chang-roberts-ring-election-checker": (364, 137, 10),
        "synchronous-termination-apalache-instance": (3851, 129, 1),
        "ewd840-apalache-instance": (2303, 302, 9),
        "yoyo-election-without-pruning": (170, 60, 19),
        "yoyo-election-with-pruning": (259, 102, 31),
    }
    for task_id, expected in expected_states.items():
        for direction in tasks[task_id]["directions"].values():
            assert (
                direction["states_generated"],
                direction["distinct_states"],
                direction["depth"],
            ) == expected

    timeout = tasks["bosco-byzantine-consensus"]
    assert timeout["classification"] == "timeout"
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 60
        for direction in timeout["directions"].values()
    )
    for task_id in {
        "lamport-bakery-model-checker",
        "lamport-fast-mutual-exclusion",
        "boulangerie-model-checker",
        "ringmaster-checkpoint-coordination",
    }:
        assert tasks[task_id]["classification"] == "infrastructure_error"
        assert tasks[task_id]["directions"] == {}
        assert "variables" in tasks[task_id]["error"]
