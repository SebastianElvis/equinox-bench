from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-kafka-kraft-replication-timeout120-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("kafka_kraft_contended", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kafka_kraft_observation_is_explicitly_non_authoritative() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    probe_module().validate_report(report)
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["execution"]["timeout_seconds_per_direction"] == 120
    assert report["execution"]["audited_timeout_retry"] is True
    assert report["execution"]["host_resource_attestation"] == {
        "serialized": False,
        "classification_authoritative": False,
        "reason": "concurrent 8-CPU semantic probe containers shared the host",
    }
    task = report["tasks"][0]
    assert task["task_id"] == "kafka-replication-kraft-v3-5"
    assert task["classification"] == "timeout"
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert all(
        direction["diagnostic"]["sany_exit_code"] == 0
        for direction in task["directions"].values()
    )


def test_kafka_kraft_contended_report_passes_frozen_check() -> None:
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

