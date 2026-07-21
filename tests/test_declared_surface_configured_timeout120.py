from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
CASES = {
    "asynchronous-byzantine-agreement": {
        "report": "declared-surface-configured-async-byzantine-timeout120-v1.json",
        "frozen_input": "declared-surface-configured-spec-first10-v1.json",
        "min_distinct": 1_990_000,
        "min_queued": 350_000,
    },
    "asynchronous-termination-abstraction": {
        "report": "declared-surface-configured-async-termination-timeout120-v1.json",
        "frozen_input": "declared-surface-configured-spec-first10-v1.json",
        "min_distinct": 2_000_000,
        "min_queued": 180_000,
    },
    "disruptor-spmc": {
        "report": "declared-surface-configured-disruptor-spmc-timeout120-v1.json",
        "frozen_input": "declared-surface-configured-spec-first10-v1.json",
        "min_distinct": 620_000,
        "min_queued": 100,
    },
    "simplified-fast-paxos": {
        "report": "declared-surface-configured-fast-paxos-timeout120-v1.json",
        "frozen_input": "declared-surface-configured-spec-first10-v1.json",
        "min_distinct": 760_000,
        "min_queued": 330_000,
    },
}


def probe_module():
    spec = importlib.util.spec_from_file_location("configured_timeout120", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("task_id", sorted(CASES))
def test_configured_retry_freezes_authoritative_timeout(task_id: str) -> None:
    case = CASES[task_id]
    report_path = ROOT / "registry" / case["report"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    probe_module().validate_report(report)
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["execution"]["timeout_seconds_per_direction"] == 120
    assert report["execution"]["audited_timeout_retry"] is True
    assert report["execution"]["host_resource_attestation"] == {
        "serialized": True,
        "classification_authoritative": True,
        "monitoring": "shared semantic-probe host lock",
    }
    assert report["selection"]["frozen_input"] == (
        "registry/" + case["frozen_input"]
    )
    task = report["tasks"][0]
    assert task["task_id"] == task_id
    assert task["classification"] == "timeout"
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    for direction in task["directions"].values():
        assert direction["verdict"] == "timeout"
        assert 120 <= direction["duration_seconds"] < 121
        assert direction["diagnostic"]["sany_exit_code"] == 0
        progress = re.findall(
            r"Progress\(\d+\).*?([\d,]+) states generated.*?"
            r"([\d,]+) distinct states found.*?([\d,]+) states left",
            direction["diagnostic"]["tlc_stdout_tail"],
        )
        assert progress
        _, distinct, queued = (
            int(value.replace(",", "")) for value in progress[-1]
        )
        assert distinct > case["min_distinct"]
        assert queued > case["min_queued"]


@pytest.mark.parametrize("task_id", sorted(CASES))
def test_configured_retry_report_passes_frozen_check(task_id: str) -> None:
    report = ROOT / "registry" / CASES[task_id]["report"]
    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--output",
            str(report),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
