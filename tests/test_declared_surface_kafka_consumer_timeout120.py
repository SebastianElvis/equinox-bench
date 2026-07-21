from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-kafka-consumer-timeout120-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("kafka_consumer_timeout120", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kafka_consumer_retry_freezes_audited_bidirectional_timeout() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    probe_module().validate_report(report)
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["execution"]["timeout_seconds_per_direction"] == 120
    assert report["execution"]["audited_timeout_retry"] is True
    assert report["execution"]["timeout_retry_policy"] == (
        "frozen_sany_clean_timeout_only_max_120_seconds_v1"
    )
    assert report["selection"]["frozen_input"] == (
        "registry/declared-surface-broad-twentyfifth1-v1.json"
    )

    task = report["tasks"][0]
    assert task["task_id"] == "kafka-consumer-group-kip-848"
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
        generated, distinct, queued = (
            int(value.replace(",", "")) for value in progress[-1]
        )
        assert generated > 1_500_000
        assert distinct > 500_000
        assert queued > 140_000


def test_kafka_consumer_retry_report_passes_frozen_check() -> None:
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

