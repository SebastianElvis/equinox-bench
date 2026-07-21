from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / (
    "registry/declared-surface-kafka-kraft-replication-"
    "timeout120-serialized-v1.json"
)


def probe_module():
    spec = importlib.util.spec_from_file_location("kafka_kraft_serialized", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kafka_kraft_serialized_retry_freezes_authoritative_timeout() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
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
        "monitoring": "docker ps showed only this probe container throughout",
    }
    task = report["tasks"][0]
    assert task["task_id"] == "kafka-replication-kraft-v3-5"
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
        assert distinct > 370_000
        assert queued > 180_000


def test_kafka_kraft_serialized_report_passes_frozen_check() -> None:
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

